# -*- coding: utf-8 -*-

from os import environ

__author__ = "Arijit Basu"
__email__ = "sayanarijit@gmail.com"
__homepage__ = "https://github.com/sayanarijit/expandvars"
__description__ = "Expand system variables Unix style"
__version__ = "v0.2"
__license__ = "MIT"
__all__ = ["Expander", "expandvars"]


ESCAPE_CHAR = "\\"


def _valid_char(char):
    return char.isalnum() or char == "_"


def _isint(val):
    try:
        int(val)
        return True
    except ValueError:
        return False


class Expander(object):
    """A class that helps expanding variables.

    Params:
        vars_ (str): System variables to expand

    Example usage: ::

        from expandvars import expandvars

        print(Expander("$PATH:$HOME/bin:${SOME_UNDEFINED_PATH:-/default/path}").result)
        # /bin:/sbin:/usr/bin:/usr/sbin:/home/you/bin:/default/path
    """

    def __init__(self, vars_):
        self._result = []
        self._buffr = []
        self.escaping = False
        if len(vars_) == 0:
            return
        variter = iter(vars_)
        c = next(variter)
        if c == ESCAPE_CHAR:
            self.escape(variter)
            return
        if c == "$":
            self.expand_var(variter)
            return
        self.expand_val(variter, c)

    def _next_or_done(self, variter):
        try:
            return next(variter)
        except StopIteration:
            self.process_buffr()
            return

    def escape(self, variter):
        if self._buffr:
            self.process_buffr()
        try:
            c = next(variter)
        except StopIteration:
            raise ValueError("escape character is not escaping anything")
        if c == "$":
            self._result.append(c)
            c = self._next_or_done(variter)
        else:
            self._result.append(ESCAPE_CHAR)
        self.expand_val(variter, c)

    def process_buffr(self):
        """TODO: Implement this function"""
        if not self._buffr:
            return
        if ":" not in self._buffr:
            self._result.append(environ.get("".join(self._buffr), ""))
            del self._buffr[:]
            return

        x, y = "".join(self._buffr).split(":", 1)
        x, y = x.strip(), y.strip()

        if y.startswith("+"):
            y = y[1:]
            if x in environ and environ[x]:
                self._result.append(y)
        elif y.startswith("-"):
            y = y[1:]
            if x not in environ or not environ[x]:
                self._result.append(y)
            else:
                self._result.append(environ[x])
        else:
            self._result.append(environ.get(x, ""))
    
        del self._buffr[:]

    def expand_var(self, variter):
        if self._buffr:
            self.process_buffr()
        c = self._next_or_done(variter)
        if not c:
            self._result.append("$")
            return
        if c == ESCAPE_CHAR:
            self.expand_val(variter, "$\\")
            return

        if c == "{":
            self.expand_modifier_var(variter)
            return

        while _valid_char(c):
            self._buffr.append(c)
            c = self._next_or_done(variter)
            if c == ESCAPE_CHAR:
                self.escape(variter)
                return
            if not c:
                self.process_buffr()
                return
        if c == "$":
            self.expand_var(variter)
            return
        self.expand_val(variter, c)

    def expand_modifier_var(self, variter):
        try:
            c = next(variter)
            while c != "}":
                self._buffr.append(c)
                c = next(variter)
        except StopIteration:
            raise ValueError(
                "${{{}: {} was never closed.".format("".join(self._buffr), repr("{"))
            )

        c = self._next_or_done(variter)
        if not c:
            self.process_buffr()
            return
        if c == "$":
            self.expand_var(variter)
            return
        self.expand_val(variter, c)

    def expand_val(self, variter, c):
        if self._buffr:
            self.process_buffr()
        while c and c != "$":
            self._result.append(c)
            c = self._next_or_done(variter)
            if c == ESCAPE_CHAR:
                self.escape(variter)
                return
        if c:
            self.expand_var(variter)

    @property
    def result(self):
        return "".join(self._result)


def expandvars(vars_):
    """Expand system variables Unix style.

    Params:
        vars_ (str): System variables to expand.

    Returns:
        str: Expanded values.

    Example usage: ::

        from expandvars import expandvars

        print(expandvars("$PATH:$HOME/bin:${SOME_UNDEFINED_PATH:-/default/path}"))
        # /bin:/sbin:/usr/bin:/usr/sbin:/home/you/bin:/default/path
    """
    return Expander(vars_).result
