import importlib

emb = importlib.import_module("06_embed_dashboard")

HTML = """<script>
/* @GEN:TIMELINE:BEGIN */
const TIMELINE = null;
/* @GEN:TIMELINE:END */
</script>"""


def test_inject_replaces_between_markers():
    out = emb.inject(HTML, 'TIMELINE', '{"steps":[1]}')
    assert 'const TIMELINE = {"steps":[1]};' in out
    assert 'const TIMELINE = null' not in out
    assert '/* @GEN:TIMELINE:BEGIN */' in out and '/* @GEN:TIMELINE:END */' in out


def test_inject_is_idempotent():
    once = emb.inject(HTML, 'TIMELINE', '{"a":1}')
    twice = emb.inject(once, 'TIMELINE', '{"a":1}')
    assert once == twice


def test_inject_missing_marker_raises():
    try:
        emb.inject(HTML, 'HOTSPOT', '{}')
        assert False, "should raise"
    except SystemExit:
        pass


def test_inject_preserves_backslashes():
    out = emb.inject(HTML, 'TIMELINE', '{"s":"a\\\\nb"}')
    assert '"a\\\\nb"' in out


def test_sources_cover_all_markers():
    assert set(emb.SOURCES.keys()) == {'TIMELINE', 'HOTSPOT', 'BUILDINGS', 'FORECAST', 'EXPLAIN'}
