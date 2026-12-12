"""Tests for dotbot_conditional plugin."""
import os
import sys
from unittest.mock import MagicMock, patch

import pytest

# Make plugin dir importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


# --- Mixin 测试 ---

class FakeMixin:
    """Concrete class for testing ConditionalMixin before implementation."""
    pass


class TestCheckPlatform:
    def test_current_platform_matches(self):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        assert m._check_platform(sys.platform) is True

    def test_other_platform_no_match(self):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        other = 'win32' if sys.platform != 'win32' else 'darwin'
        assert m._check_platform(other) is False

    def test_negation_current_platform(self):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        assert m._check_platform('!' + sys.platform) is False

    def test_negation_other_platform(self):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        other = 'win32' if sys.platform != 'win32' else 'darwin'
        assert m._check_platform('!' + other) is True


class TestCheckHostname:
    def test_string_match(self, monkeypatch):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        monkeypatch.setattr('socket.gethostname', lambda: 'myhost.local')
        assert m._check_hostname('myhost') is True

    def test_string_no_match(self, monkeypatch):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        monkeypatch.setattr('socket.gethostname', lambda: 'myhost.local')
        assert m._check_hostname('other') is False

    def test_list_match(self, monkeypatch):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        monkeypatch.setattr('socket.gethostname', lambda: 'myhost.local')
        assert m._check_hostname(['myhost', 'other']) is True

    def test_list_no_match(self, monkeypatch):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        monkeypatch.setattr('socket.gethostname', lambda: 'myhost.local')
        assert m._check_hostname(['a', 'b', 'c']) is False

    def test_long_fqdn_uses_short(self, monkeypatch):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        monkeypatch.setattr('socket.gethostname', lambda: 'work.corp.example.com')
        assert m._check_hostname('work') is True


class TestCheckEnv:
    def test_var_exists(self, monkeypatch):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        monkeypatch.setenv('TEST_VAR', 'hello')
        assert m._check_env('TEST_VAR') is True

    def test_var_not_exists(self, monkeypatch):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        monkeypatch.delenv('NONEXISTENT_DOTBOT_VAR', raising=False)
        assert m._check_env('NONEXISTENT_DOTBOT_VAR') is False

    def test_var_value_match(self, monkeypatch):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        monkeypatch.setenv('TEST_VAR', 'hello')
        assert m._check_env('TEST_VAR=hello') is True
        assert m._check_env('TEST_VAR=world') is False

    def test_negation_var_exists(self, monkeypatch):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        monkeypatch.setenv('TEST_VAR', 'hello')
        assert m._check_env('!TEST_VAR') is False

    def test_negation_var_not_exists(self, monkeypatch):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        monkeypatch.delenv('NONEXISTENT_DOTBOT_VAR', raising=False)
        assert m._check_env('!NONEXISTENT_DOTBOT_VAR') is True


class TestMatches:
    def test_empty_conditions_always_true(self):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        assert m._matches({}) is True

    def test_single_condition_match(self):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        assert m._matches({'platform': sys.platform}) is True

    def test_and_logic_all_must_pass(self, monkeypatch):
        from dotbot_conditional import ConditionalMixin
        m = ConditionalMixin()
        m._log = MagicMock()
        monkeypatch.setattr('socket.gethostname', lambda: 'myhost')
        # both pass
        assert m._matches({'platform': sys.platform, 'hostname': 'myhost'}) is True
        # hostname fails
        assert m._matches({'platform': sys.platform, 'hostname': 'other'}) is False


class TestIfBlock:
    def _make_plugin(self):
        from dotbot_conditional import IfBlock
        context = MagicMock()
        context.options.return_value = MagicMock(
            plugins=[], plugin_dirs=[], disable_built_in_plugins=True,
            only=None, skip=None
        )
        plugin = IfBlock(context)
        plugin._log = MagicMock()
        return plugin

    def test_can_handle_if(self):
        plugin = self._make_plugin()
        assert plugin.can_handle('if') is True
        assert plugin.can_handle('link') is False

    def test_met_called_when_condition_matches(self):
        plugin = self._make_plugin()
        with patch.object(plugin, '_dispatch', return_value=True) as mock_dispatch:
            result = plugin.handle('if', {
                'platform': sys.platform,
                'met': [{'link': {'~/.zshrc': 'zshrc'}}]
            })
        assert result is True
        mock_dispatch.assert_called_once_with([{'link': {'~/.zshrc': 'zshrc'}}])

    def test_unmet_called_when_condition_fails(self):
        plugin = self._make_plugin()
        other = 'win32' if sys.platform != 'win32' else 'darwin'
        with patch.object(plugin, '_dispatch', return_value=True) as mock_dispatch:
            result = plugin.handle('if', {
                'platform': other,
                'met': [{'link': {'~/.zshrc': 'zshrc'}}],
                'unmet': [{'shell': ['echo skipped']}]
            })
        assert result is True
        mock_dispatch.assert_called_once_with([{'shell': ['echo skipped']}])

    def test_returns_true_when_no_met_unmet(self):
        plugin = self._make_plugin()
        result = plugin.handle('if', {'platform': sys.platform})
        assert result is True

    def test_invalid_data_returns_false(self):
        plugin = self._make_plugin()
        result = plugin.handle('if', 'not a dict')
        assert result is False


class TestConditionalLink:
    def _make_plugin(self):
        from dotbot_conditional import ConditionalLink
        context = MagicMock()
        plugin = ConditionalLink(context)
        plugin._log = MagicMock()
        return plugin

    def test_can_handle_clink(self):
        plugin = self._make_plugin()
        assert plugin.can_handle('clink') is True
        assert plugin.can_handle('link') is False

    def test_passes_matching_entries_to_link(self):
        from dotbot.plugins import Link
        plugin = self._make_plugin()
        data = {
            '~/.config/nvim/': {
                'path': 'configs/nvim/**',
                'glob': True,
                'platform': sys.platform,
            },
            '~/.other/': {
                'path': 'other/**',
                'glob': True,
                'platform': 'NONEXISTENT_PLATFORM_XYZ',
            }
        }
        with patch.object(Link, 'handle', return_value=True) as mock_link:
            result = plugin.handle('clink', data)
        assert result is True
        # Only the matching entry should be passed to Link
        called_data = mock_link.call_args[0][1]
        assert '~/.config/nvim/' in called_data
        assert '~/.other/' not in called_data
        # Condition keys stripped from spec
        assert 'platform' not in called_data['~/.config/nvim/']

    def test_returns_true_when_nothing_matches(self):
        plugin = self._make_plugin()
        data = {
            '~/.config/nvim/': {
                'path': 'configs/nvim/**',
                'platform': 'NONEXISTENT_PLATFORM_XYZ',
            }
        }
        result = plugin.handle('clink', data)
        assert result is True


class TestCheckDistro:
    def test_missing_distro_fails_closed(self, monkeypatch):
        import dotbot_conditional as mod
        monkeypatch.setattr(mod, '_distro', None)
        m = mod.ConditionalMixin()
        m._log = MagicMock()
        assert m._check_distro('arch') is False
        m._log.error.assert_called()


class TestDryRunSupport:
    def test_if_and_clink_declare_dry_run(self):
        from dotbot_conditional import ConditionalLink, IfBlock
        assert IfBlock.supports_dry_run is True
        assert ConditionalLink.supports_dry_run is True
