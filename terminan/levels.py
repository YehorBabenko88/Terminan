"""Level computation belongs to the source owner; historical implementation remains in Git."""
from .data import SourceUnavailable

def untouched_levels(*args, **kwargs):
    raise SourceUnavailable("owner levels producer not bound")

def merge_levels(*args, **kwargs):
    raise SourceUnavailable("owner levels producer not bound")
