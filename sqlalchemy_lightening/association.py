import logging

from sqlalchemy import event
from sqlalchemy.orm import (
    RelationshipProperty,
    Session,
    foreign,
    object_session,
)
from sqlalchemy.sql.schema import Column, Index
from sqlalchemy.types import Integer, String

from . import LighteningBase
from .relationship import resolve_argument, set_join_arg
from .result_list import ResultList

logger = logging.getLogger(__name__)


__all__ = [
    'association',
    'init_assocs',
]


association_cls = None
class AssociationProxy(object):
    def __getattribute__(self, name):
        return getattr(association_cls, name)
    def __str__(self):
        return str(association_cls)
    def __repr__(self):
        return repr(association_cls)

Association = AssociationProxy()


# deleting a parent cascades through the association table.  each association
# registers a rule; a single session listener applies them all, draining a
# worklist so cascades recurse (and run through the ORM, keeping the session's
# identity map consistent).
_cascade_rules = []  # (from_class, assoc_type, to_class, cascade_delete)
_cascade_listener_installed = False


def _install_cascade_listener():
    global _cascade_listener_installed
    if not _cascade_listener_installed:
        event.listen(Session, 'before_flush', _cascade_deletes)
        _cascade_listener_installed = True


def _cascade_deletes(session, flush_context, instances):
    worklist = list(session.deleted)
    seen = set()

    while worklist:
        obj = worklist.pop()
        if id(obj) in seen:
            continue
        seen.add(id(obj))

        for from_class, assoc_type, to_class, cascade_delete in _cascade_rules:
            if not isinstance(obj, from_class):
                continue

            for assoc in _associations_from(session, assoc_type, obj):
                if cascade_delete:
                    target = session.get(to_class, assoc.to_id)
                    if target is not None and id(target) not in seen:
                        session.delete(target)
                        worklist.append(target)

                if assoc in session.new:
                    # not yet written, so there's nothing to delete
                    session.expunge(assoc)
                else:
                    session.delete(assoc)


def _associations_from(session, assoc_type, obj):
    '''association rows from `obj`, including ones still pending in the flush'''
    cls = association_cls
    from_type = obj.__class__.__name__

    flushed = session.query(cls).filter(
        cls.assoc_type == assoc_type,
        cls.from_id == obj.id,
        cls.from_type == from_type,
    ).all()

    pending = [
        assoc for assoc in session.new
        if isinstance(assoc, cls)
        and assoc.assoc_type == assoc_type
        and assoc.from_id == obj.id
        and assoc.from_type == from_type
    ]

    return flushed + pending


def init_assocs(base_cls, tablename=None):
    '''
    Initialize association library and establish a sqlalchemy model
    to persist associations.
    '''
    global association_cls

    if association_cls:
        raise ValueError(
            'Association class already initialized: ', association_cls
        )

    # create new type to model the assoc table
    association_cls = type('Association', (AssociationBase, base_cls), {})
    if tablename:
        association_cls.__tablename__ = tablename


def association(to_class, **kwargs):
    if association_cls is None:
        raise Exception(
            'must initialize Association table via init_assocs()'
        )

    # upgrade collection class
    if kwargs.get('collection_class') is None:
        kwargs['collection_class'] = ResultList

    return AssociationProperty(to_class, **kwargs)


class AssociationProperty(RelationshipProperty):
    # safe to reuse the superclass cache key; we only customize init-time
    # join construction, not query compilation
    inherit_cache = True

    def __init__(self, to_class, **kwargs):
        self.assoc_type = kwargs.pop('type', None)

        # the association manages its own persistence via events, so it tracks
        # cascade intent itself rather than relying on the native relationship
        # cascade (which viewonly relationships strip in SQLAlchemy 2.0).
        cascade = kwargs.pop('cascade', None) or ''
        self.assoc_cascade = { c.strip() for c in cascade.split(',') if c.strip() }

        super(AssociationProperty, self).__init__(
            to_class,
            viewonly=True,
            primaryjoin=lambda: None,  # stub for now
            **kwargs
        )


    def do_init(self):
        to_class = resolve_argument(self)
        from_class = self.parent.class_

        if self.assoc_type is None:
            # default to the field name
            self.assoc_type = self.key

        # build join now that parent's class is known
        primaryjoin = foreign(Association.assoc_type) == self.assoc_type
        primaryjoin &= foreign(Association.from_id) == from_class.id
        primaryjoin &= foreign(Association.from_type) == from_class.__name__
        set_join_arg(self, 'primaryjoin', primaryjoin)

        set_join_arg(self, 'secondary', Association.__table__)

        secondaryjoin = Association.to_id == foreign(to_class.id)
        secondaryjoin &= Association.to_type == to_class.__name__
        set_join_arg(self, 'secondaryjoin', secondaryjoin)


        if self.assoc_type == self.key:
            type_msg = ''
        else:
            type_msg = '  (%s)' % self.assoc_type

        logger.info(
            'association: %s.%s => %s%s' % (
                from_class.__name__,
                self.key,
                to_class.__name__,
                type_msg,
            )
        )

        # wire up collection operations so they persist
        field = getattr(from_class, self.key)

        if self.uselist == False:
            # active_history loads the prior value so it can be unlinked;
            # otherwise 2.0 passes a LoaderCallableStatus sentinel for oldvalue
            @event.listens_for(field, 'set', active_history=True)
            def on_set(target, value, oldvalue, initiator):
                if oldvalue:
                    Association.delete(self.assoc_type, target, oldvalue)

                    if 'delete-orphan' in self.assoc_cascade:
                        oldvalue.delete()

                if value:
                    Association.add(self.assoc_type, target, value)
        else:
            @event.listens_for(field, 'append')
            def on_append(target, value, initiator):
                # check/warn for null target.id or value.id ??
                Association.add(self.assoc_type, target, value)

            @event.listens_for(field, 'remove')
            def on_remove(target, value, initiator):
                Association.delete(self.assoc_type, target, value)

                if 'delete-orphan' in self.assoc_cascade:
                    value.delete()


        # register the cascade rule for when a parent is deleted; with a
        # delete cascade ('delete' or 'all'), also delete the associated objects
        cascade_delete = bool(self.assoc_cascade & { 'delete', 'all' })
        _cascade_rules.append(
            (from_class, self.assoc_type, to_class, cascade_delete)
        )
        _install_cascade_listener()

        return super(AssociationProperty, self).do_init()



class AssociationBase(LighteningBase):
    __tablename__ = 'sal_association'


    assoc_type = Column(String(40))
    from_id = Column(Integer)
    from_type = Column(String(40))
    to_id = Column(Integer)
    to_type = Column(String(40))

    __table_args__ = (
        Index('idx_sal_assoc_join', 'assoc_type', 'from_type', 'from_id'),
    )


    @classmethod
    def add(cls, assoc_type, from_, to):
        # persist the linked objects so they have ids; this mirrors SQLAlchemy's
        # save-update cascade, eg. ww.employees << Employee(name='new')
        if from_.id is None or to.id is None:
            session = object_session(from_) or object_session(to)
            if session is None:
                raise ValueError(
                    'cannot associate objects outside of a session: %r, %r' % (
                        from_, to,
                    )
                )

            for obj in (from_, to):
                if obj not in session:
                    session.add(obj)
            session.flush()

        assoc = cls(
            assoc_type=assoc_type,
            from_id=from_.id,
            from_type=from_.__class__.__name__,
            to_id=to.id,
            to_type=to.__class__.__name__,
        )
        # stage only; the caller decides when to flush
        cls.query.session.add(assoc)
        return assoc


    @classmethod
    def load(cls, assoc_type, from_, to):
        return cls.where(
            assoc_type=assoc_type,
            from_id=from_.id,
            from_type=from_.__class__.__name__,
            to_id=to.id,
            to_type=to.__class__.__name__,
        )


    @classmethod
    def delete(cls, assoc_type, from_, to):
        return cls.load(assoc_type, from_, to).delete()


    def __repr__(self):
        return '%s(%s).%s => %s(%s)' % (
            self.from_type,
            self.from_id,
            self.assoc_type,
            self.to_type,
            self.to_id,
        )
