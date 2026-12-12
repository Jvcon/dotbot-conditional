"""
dotbot-conditional: unified conditional plugin for dotbot.

Directives:
  if    - conditional block (met/unmet branches)
  clink - conditional link (inline conditions per destination)

Conditions (AND logic, all must match):
  platform: darwin|linux|win32        (sys.platform, ! negation)
  distro:   arch|ubuntu|anylinux|...  (distro.id(), ! negation)
  hostname: myhost or [host1, host2]  (short hostname, list=OR)
  env:      VAR or VAR=value          (env var, ! negation)
"""
import glob
import os
import socket
import sys
from typing import Any

import dotbot
from dotbot.dispatcher import Dispatcher
from dotbot.plugins import Clean, Create, Link, Shell
from dotbot.util import module

try:
    import distro as _distro
except ImportError:
    _distro = None

# All known distro IDs from distro library
_BSD_DISTROS = frozenset({
    'openbsd', 'netbsd', 'freebsd', 'midnightbsd',
})
_LINUX_DISTROS = frozenset({
    'ubuntu', 'debian', 'arch', 'fedora', 'rhel', 'centos',
    'opensuse', 'sles', 'amazon', 'alpine', 'elementary', 'linuxmint',
    'gentoo', 'raspbian', 'scientific', 'slackware', 'oracle',
    'cloudlinux', 'exherbo', 'ibm_powerkvm', 'kvmibm', 'mageia',
    'mandriva', 'parallels', 'pidora', 'xenserver',
})
_CONDITION_KEYS = frozenset({'platform', 'distro', 'hostname', 'env'})


class ConditionalMixin:
    """Condition-checking logic shared by IfBlock and ConditionalLink."""

    def _negate(self, value: str):
        """Return (negated: bool, actual_value: str)."""
        if isinstance(value, str) and value.startswith('!'):
            return True, value[1:]
        return False, value

    def _check_platform(self, value: str) -> bool:
        """Match sys.platform. Supports ! prefix."""
        negated, val = self._negate(value)
        result = sys.platform.lower() == val.lower()
        return (not result) if negated else result

    def _check_distro(self, value: str) -> bool:
        """Match distro id. Supports anylinux, anybsd, ! prefix."""
        if _distro is None:
            self._log.error(
                'distro package not installed; cannot evaluate distro condition'
            )
            return False
        negated, val = self._negate(value)
        did = _distro.id()
        if val == 'anylinux':
            result = did in _LINUX_DISTROS
        elif val == 'anybsd':
            result = did in _BSD_DISTROS
        else:
            result = did == val
        return (not result) if negated else result

    def _check_hostname(self, value) -> bool:
        """Match short hostname. value can be str or list (list = OR)."""
        current = socket.gethostname().split('.')[0]
        if isinstance(value, list):
            return current in value
        return current == value

    def _check_env(self, value: str) -> bool:
        """Match env var. Supports VAR, VAR=value, !VAR, !VAR=value."""
        negated, val = self._negate(value)
        if '=' in val:
            name, expected = val.split('=', 1)
            result = os.environ.get(name) == expected
        else:
            result = val in os.environ
        return (not result) if negated else result

    def _matches(self, conditions: dict) -> bool:
        """Return True only if ALL conditions pass (AND logic)."""
        checkers = {
            'platform': self._check_platform,
            'distro': self._check_distro,
            'hostname': self._check_hostname,
            'env': self._check_env,
        }
        for key, val in conditions.items():
            checker = checkers.get(key)
            if checker is not None and not checker(val):
                return False
        return True

    def _load_plugins(self):
        """Reload all plugins for nested Dispatcher (includes custom plugins)."""
        plugin_paths = list(self._context.options().plugins)
        plugins = []
        for d in self._context.options().plugin_dirs:
            for path in glob.glob(os.path.join(d, '*.py')):
                plugin_paths.append(path)
        for path in plugin_paths:
            plugins.extend(module.load(os.path.abspath(path)))
        if not self._context.options().disable_built_in_plugins:
            plugins.extend([Clean, Create, Link, Shell])
        return plugins

    def _dispatch(self, data: Any) -> bool:
        """Run nested task list via a fresh Dispatcher."""
        dispatcher = Dispatcher(
            self._context.base_directory(),
            only=self._context.options().only,
            skip=self._context.options().skip,
            options=self._context.options(),
            plugins=self._load_plugins(),
        )
        return dispatcher.dispatch(data)


class IfBlock(dotbot.Plugin, ConditionalMixin):
    """
    Directive: if

    Runs 'met' block if ALL conditions pass, 'unmet' block otherwise.
    Either branch is optional.

    Example:
        - if:
            platform: darwin
            hostname: [work-mac, home-mac]
            met:
              - brewfile:
                  file: bootstrap/Brewfile
            unmet:
              - shell:
                  - command: echo "not macOS, skipping Brewfile"
    """

    supports_dry_run = True

    def can_handle(self, directive: str) -> bool:
        return directive == 'if'

    def handle(self, directive: str, data: Any) -> bool:
        if not isinstance(data, dict):
            self._log.error('if: data must be a mapping, got %s', type(data))
            return False
        conditions = {k: v for k, v in data.items() if k not in ('met', 'unmet')}
        matched = self._matches(conditions)
        if matched and 'met' in data:
            return self._dispatch(data['met'])
        if not matched and 'unmet' in data:
            return self._dispatch(data['unmet'])
        return True


class ConditionalLink(dotbot.Plugin, ConditionalMixin):
    """
    Directive: clink (conditional link)

    Wraps dotbot's built-in Link plugin. Each destination entry may
    include condition keys (platform/distro/hostname/env) that are
    evaluated at runtime; non-matching entries are silently skipped.
    Condition keys are stripped before passing to Link.

    Example:
        - clink:
            ~/.config/nvim/:
              path: configs/nvim/**
              glob: true
              platform: "!win32"
            ~/scoop/persist/neovim/:
              path: configs/nvim/**
              glob: true
              platform: win32
    """

    supports_dry_run = True

    def can_handle(self, directive: str) -> bool:
        return directive == 'clink'

    def handle(self, directive: str, data: Any) -> bool:
        if not isinstance(data, dict):
            self._log.error('clink: data must be a mapping, got %s', type(data))
            return False
        filtered = {}
        for dest, spec in data.items():
            if isinstance(spec, dict):
                conditions = {k: v for k, v in spec.items() if k in _CONDITION_KEYS}
                link_spec = {k: v for k, v in spec.items() if k not in _CONDITION_KEYS}
            else:
                conditions = {}
                link_spec = spec
            if self._matches(conditions):
                filtered[dest] = link_spec
        if not filtered:
            return True
        link_plugin = Link(self._context)
        return link_plugin.handle('link', filtered)
