"""scripts/figure_index.py and figure_paths.py on a temporary figures folder (no project files)."""

import json

import pytest

import figure_index as fi
import figure_paths as fp


def tree(tmp_path):
    (tmp_path / "learning").mkdir()
    (tmp_path / "pilots").mkdir()
    (tmp_path / "_scratch").mkdir()
    (tmp_path / "learning" / "a.png").write_bytes(b"x" * 2048)
    (tmp_path / "learning" / "a.csv").write_text("1")
    (tmp_path / "learning" / "a_provenance.json").write_text(json.dumps({"command": "learning_figure.py --mode paper | x"}))
    (tmp_path / "learning" / "a.svg").write_text("<svg/>")
    (tmp_path / "pilots" / "b.png").write_bytes(b"y")
    (tmp_path / "_scratch" / "c.png").write_bytes(b"z" * 10)
    return tmp_path


def test_every_topic_has_a_section_the_images_are_listed_with_companions_and_the_command_and_scratch_is_one_line(tmp_path):
    text = fi.build_index(tree(tmp_path))
    for topic in fp.TOPICS:
        assert f"## {topic}" in text
    assert "`learning/a.png` | 2.0 KB" in text and "`learning/a.svg`" in text and "`pilots/b.png`" in text
    row = next(l for l in text.splitlines() if l.startswith("| `learning/a.png`"))
    assert row.endswith("| learning_figure.py --mode paper \\| x |") and "| 2 |" in row                 # the companions: a.csv and a_provenance.json (the svg is an image of its own)
    assert "1 images" in text and "`_scratch/c.png`" not in text
    assert "(none)" in text                                                                              # a topic without figures


def test_the_check_notices_a_new_figure_and_a_folder_outside_the_topics_is_refused(tmp_path):
    root = tree(tmp_path)
    (root / "INDEX.md").write_text(fi.build_index(root))
    with pytest.raises(SystemExit) as same:
        fi.main(["--root", str(root), "--check"])
    assert same.value.code == 0
    (root / "pilots" / "new.png").write_bytes(b"n")
    with pytest.raises(SystemExit) as changed:
        fi.main(["--root", str(root), "--check"])
    assert changed.value.code == 1
    with pytest.raises(ValueError):
        fp.figure_dir("elsewhere")
    assert fp.figure_path("pilots", "x.png") == fp.FIGURES / "pilots" / "x.png"
