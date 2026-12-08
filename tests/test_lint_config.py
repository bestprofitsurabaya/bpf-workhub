from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ruff_config_ada_dan_rule_minimal():
    config = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
    assert '[tool.ruff]' in config
    assert 'target-version = "py311"' in config
    for rule in ('E9', 'F63', 'F7', 'F82'):
        assert f'"{rule}"' in config


def test_eslint_config_dan_script():
    config = (ROOT / 'frontend' / 'eslint.config.js').read_text(encoding='utf-8')
    assert 'eslint-plugin-vue' in config
    assert 'no-undef' in config
    assert 'no-unused-vars' in config
    package = (ROOT / 'frontend' / 'package.json').read_text(encoding='utf-8')
    assert '"lint": "eslint src"' in package
