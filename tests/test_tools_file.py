# tests/test_tools_file.py
from wise.tools.file_ops import list_files, read_file, write_file


def test_read_file(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("hello world")
    result = read_file(str(f))
    assert result == "hello world"


def test_read_file_not_found():
    result = read_file("/nonexistent/path/file.txt")
    assert "Error" in result or "error" in result


def test_write_file(tmp_path):
    f = tmp_path / "output.txt"
    result = write_file(str(f), "new content")
    assert result["success"]
    assert f.read_text() == "new content"


def test_write_file_creates_dirs(tmp_path):
    f = tmp_path / "sub" / "dir" / "output.txt"
    result = write_file(str(f), "content")
    assert result["success"]
    assert f.read_text() == "content"


def test_list_files(tmp_path):
    (tmp_path / "a.py").touch()
    (tmp_path / "b.py").touch()
    (tmp_path / "sub").mkdir()
    result = list_files(str(tmp_path))
    assert "a.py" in result
    assert "b.py" in result
    assert "sub" in result


def test_list_files_not_found():
    result = list_files("/nonexistent/path")
    assert "Error" in result or "error" in result
