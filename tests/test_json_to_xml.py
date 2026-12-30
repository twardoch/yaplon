import pytest
import tempfile
import os
import io
import json
import xmltodict  # For robust XML comparison

from yaplon import reader, writer
from tests.helpers import (
    assert_xml_strings_equal_for_j2x,  # Renamed in helpers
    resolve_cli_tool,
    run_yaplon_command,
    run_yaplon_pipe_command,
)

# --- Test Data ---

SAMPLE_JSON_STRING = '{"name": "Test JSON for XML", "version": 1.0, "items": [1, "two"], "details": {"status": "active", "count": 42}}'
SAMPLE_JSON_DICT_TYPED = {
    "name": "Test JSON for XML",
    "version": 1.0,
    "items": [1, "two"],
    "details": {"status": True, "count": 42},
}


EXPECTED_XML_PRETTY_DEFAULT_ROOT = """\
<?xml version="1.0" encoding="utf-8"?>
<root>
	<name>Test JSON for XML</name>
	<version>1.0</version>
	<items>1</items>
	<items>two</items>
	<details>
		<status>active</status>
		<count>42</count>
	</details>
</root>
"""
EXPECTED_XML_MINIFIED_DEFAULT_ROOT = '<?xml version="1.0" encoding="utf-8"?><root><name>Test JSON for XML</name><version>1.0</version><items>1</items><items>two</items><details><status>active</status><count>42</count></details></root>'

EXPECTED_XML_PRETTY_CUSTOM_ROOT = """\
<?xml version="1.0" encoding="utf-8"?>
<customRoot>
	<name>Test JSON for XML</name>
	<version>1.0</version>
	<items>1</items>
	<items>two</items>
	<details>
		<status>active</status>
		<count>42</count>
	</details>
</customRoot>
"""

EXPECTED_XML_PRETTY_WRAP_TAG_DICT2XML = """\
<data>
  <name>Test JSON for XML</name>
  <version>1.0</version>
  <items>1</items>
  <items>two</items>
  <details>
    <status>active</status>
    <count>42</count>
  </details>
</data>
"""

JSON_SINGLE_KEY_STRING = '{"mydata": {"item": "value", "number": 10}}'
EXPECTED_XML_SINGLE_KEY_ROOT = """\
<?xml version="1.0" encoding="utf-8"?>
<mydata>
	<item>value</item>
	<number>10</number>
</mydata>
"""

JSON_WITH_INTERNAL_BYTES_REPR = (
    '{"field": "text", "binary": {"__bytes__": true, "base64": "SGVsbG8="}}'
)
EXPECTED_XML_WITH_BYTES_AS_B64_STRING = """\
<?xml version="1.0" encoding="utf-8"?>
<root>
	<field>text</field>
	<binary>SGVsbG8=</binary>
</root>
"""

# --- Tests ---


def test_json_to_xml_via_writer_functions():
    with io.StringIO(SAMPLE_JSON_STRING) as string_io_input:
        json_data = reader.json(string_io_input)

    string_io_xml_default = io.StringIO()
    writer.xml(json_data, string_io_xml_default, mini=False, root="root")
    actual_xml_default = string_io_xml_default.getvalue()
    assert_xml_strings_equal_for_j2x(
        actual_xml_default, EXPECTED_XML_PRETTY_DEFAULT_ROOT
    )

    string_io_xml_mini = io.StringIO()
    writer.xml(json_data, string_io_xml_mini, mini=True, root="root")
    actual_xml_mini = string_io_xml_mini.getvalue()
    assert_xml_strings_equal_for_j2x(
        actual_xml_mini, EXPECTED_XML_MINIFIED_DEFAULT_ROOT
    )

    string_io_xml_tag = io.StringIO()
    writer.xml(json_data, string_io_xml_tag, mini=False, tag="data")
    actual_xml_tag = string_io_xml_tag.getvalue()
    assert_xml_strings_equal_for_j2x(
        actual_xml_tag, EXPECTED_XML_PRETTY_WRAP_TAG_DICT2XML, is_dict2xml_output=True
    )


def test_j2x_cli_default():
    output_content, stderr = run_yaplon_command(
        ["j2x"],
        input_content=SAMPLE_JSON_STRING,
        input_suffix=".json",
        output_suffix=".xml",
    )
    assert stderr == ""
    assert_xml_strings_equal_for_j2x(output_content, EXPECTED_XML_PRETTY_DEFAULT_ROOT)


def test_j2x_cli_minified():
    output_content, stderr = run_yaplon_command(
        ["j2x", "-m"],
        input_content=SAMPLE_JSON_STRING,
        input_suffix=".json",
        output_suffix=".xml",
    )
    assert stderr == ""
    assert_xml_strings_equal_for_j2x(output_content, EXPECTED_XML_MINIFIED_DEFAULT_ROOT)


def test_j2x_cli_custom_root():
    output_content, stderr = run_yaplon_command(
        ["j2x", "-R", "customRoot"],
        input_content=SAMPLE_JSON_STRING,
        input_suffix=".json",
        output_suffix=".xml",
    )
    assert stderr == ""
    assert_xml_strings_equal_for_j2x(output_content, EXPECTED_XML_PRETTY_CUSTOM_ROOT)


def test_j2x_cli_single_key_json_as_root():
    output_content, stderr = run_yaplon_command(
        ["j2x"],
        input_content=JSON_SINGLE_KEY_STRING,
        input_suffix=".json",
        output_suffix=".xml",
    )
    assert stderr == ""
    assert_xml_strings_equal_for_j2x(output_content, EXPECTED_XML_SINGLE_KEY_ROOT)


def test_j2x_cli_wrap_tag():
    output_content, stderr = run_yaplon_command(
        ["j2x", "-t", "data"],
        input_content=SAMPLE_JSON_STRING,
        input_suffix=".json",
        output_suffix=".xml",
    )
    assert stderr == ""
    assert_xml_strings_equal_for_j2x(
        output_content, EXPECTED_XML_PRETTY_WRAP_TAG_DICT2XML, is_dict2xml_output=True
    )


def test_json22xml_cli_default():
    output_content, stderr = run_yaplon_command(
        [],
        input_content=SAMPLE_JSON_STRING,
        input_suffix=".json",
        output_suffix=".xml",
        cli_tool_name="json22xml",
    )
    assert stderr == ""
    assert_xml_strings_equal_for_j2x(output_content, EXPECTED_XML_PRETTY_DEFAULT_ROOT)


def test_json22xml_cli_minified_custom_root():
    output_content, stderr = run_yaplon_command(
        ["-m", "-R", "customRoot"],
        input_content=SAMPLE_JSON_STRING,
        input_suffix=".json",
        output_suffix=".xml",
        cli_tool_name="json22xml",
    )
    assert stderr == ""
    expected_minified_custom_root = '<?xml version="1.0" encoding="utf-8"?><customRoot><name>Test JSON for XML</name><version>1.0</version><items>1</items><items>two</items><details><status>active</status><count>42</count></details></customRoot>'
    assert_xml_strings_equal_for_j2x(output_content, expected_minified_custom_root)


# --- Piping Tests ---
def test_j2x_cli_pipe_default():
    stdout_content, stderr = run_yaplon_pipe_command(
        ["j2x"], input_data=SAMPLE_JSON_STRING
    )
    assert stderr == ""
    assert_xml_strings_equal_for_j2x(stdout_content, EXPECTED_XML_PRETTY_DEFAULT_ROOT)


def test_j2x_cli_pipe_wrap_tag_minified():
    stdout_content, stderr = run_yaplon_pipe_command(
        ["j2x", "-t", "data", "-m"], input_data=SAMPLE_JSON_STRING
    )
    assert stderr == ""
    expected_minified_dict2xml = "<data><name>Test JSON for XML</name><version>1.0</version><items>1</items><items>two</items><details><status>active</status><count>42</count></details></data>"
    assert_xml_strings_equal_for_j2x(
        stdout_content, expected_minified_dict2xml, is_dict2xml_output=True
    )


def test_j2x_cli_with_internal_bytes():
    output_content, stderr = run_yaplon_command(
        ["j2x"],
        input_content=JSON_WITH_INTERNAL_BYTES_REPR,
        input_suffix=".json",
        output_suffix=".xml",
    )
    assert stderr == ""
    assert_xml_strings_equal_for_j2x(
        output_content, EXPECTED_XML_WITH_BYTES_AS_B64_STRING
    )


# --- Issue #7 Regression Tests ---


def test_j2x_and_json22xml_cli_input_file_to_stdout():
    """Regression test for issue #7: `-i INPUT.json` without `-o` writes XML to stdout."""
    import subprocess
    from xml.etree import ElementTree as ET

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", encoding="utf-8", delete=False
    ) as infile:
        infile.write(SAMPLE_JSON_STRING)
        input_path = infile.name

    try:
        yaplon_bin = resolve_cli_tool("yaplon")
        json22xml_bin = resolve_cli_tool("json22xml")
        for cmd in ([yaplon_bin, "j2x", "-i", input_path], [json22xml_bin, "-i", input_path]):
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
            assert proc.returncode == 0, f"{cmd} failed: {proc.stderr}"
            assert proc.stderr == ""
            assert proc.stdout.strip() != ""
            ET.fromstring(proc.stdout.strip())
            assert_xml_strings_equal_for_j2x(
                proc.stdout, EXPECTED_XML_PRETTY_DEFAULT_ROOT
            )
    finally:
        if os.path.exists(input_path):
            os.remove(input_path)


def test_j2x_top_level_json_lists():
    """Top-level JSON arrays (scalars, objects, empty) produce valid single-root XML."""
    from xml.etree import ElementTree as ET

    list_cases = [
        ("[1, 2, 3]", ["1", "2", "3"]),
        ('[{"name": "Alice"}, {"name": "Bob"}]', None),
        ("[]", []),
    ]
    for raw_json, expected_texts in list_cases:
        out = io.StringIO()
        writer.xml(reader.json(io.StringIO(raw_json)), out)
        xml_str = out.getvalue().strip()
        root_el = ET.fromstring(xml_str)
        assert root_el.tag == "root"
        if expected_texts is not None:
            assert [el.text for el in root_el.findall("item")] == expected_texts
        else:
            names = [el.findtext("name") for el in root_el.findall("item")]
            assert names == ["Alice", "Bob"]


def test_j2x_wrap_tag_top_level_lists():
    """Top-level JSON arrays under `-t` (`dict2xml`) emit valid single-root XML."""
    from xml.etree import ElementTree as ET

    for mini in (False, True):
        cli_args = ["j2x", "-t", "wrap"] + (["-m"] if mini else [])

        # Scalar list
        scalar_xml, stderr = run_yaplon_pipe_command(cli_args, input_data="[1, 2]")
        assert stderr == ""
        scalar_root = ET.fromstring(scalar_xml.strip())
        assert scalar_root.tag == "wrap"
        assert [el.text for el in scalar_root.findall("item")] == ["1", "2"]

        # Object list
        obj_xml, stderr = run_yaplon_pipe_command(
            cli_args, input_data='[{"a": 1}, {"a": 2}]'
        )
        assert stderr == ""
        obj_root = ET.fromstring(obj_xml.strip())
        assert obj_root.tag == "wrap"
        assert [el.findtext("a") for el in obj_root.findall("item")] == ["1", "2"]

        # Empty list
        empty_xml, stderr = run_yaplon_pipe_command(cli_args, input_data="[]")
        assert stderr == ""
        empty_root = ET.fromstring(empty_xml.strip())
        assert empty_root.tag == "wrap"
        assert list(empty_root) == []


def test_j2x_single_key_list_and_nested_structures():
    """A single-key JSON dict whose value is a list is wrapped under root for valid XML."""
    from xml.etree import ElementTree as ET

    nested_json = json.dumps(
        {
            "users": [
                {"name": "Alice & Bob", "tags": ["x", "y"]},
                {"name": "Carol", "tags": ["z"]},
            ]
        }
    )
    out = io.StringIO()
    writer.xml(reader.json(io.StringIO(nested_json)), out)
    xml_str = out.getvalue().strip()
    root_el = ET.fromstring(xml_str)
    assert root_el.tag == "root"
    users = root_el.findall("users")
    assert len(users) == 2
    assert users[0].findtext("name") == "Alice & Bob"
    assert [t.text for t in users[0].findall("tags")] == ["x", "y"]
    assert users[1].findtext("name") == "Carol"


def test_j2x_special_xml_characters_escaped():
    """Special XML characters (<, >, &, quotes) are escaped and round-trip cleanly."""
    from xml.etree import ElementTree as ET

    payload = {"message": "1 < 2 & 3 > 0 \"double\" 'single'", "nested": {"expr": "a & b"}}
    raw_json = json.dumps(payload)

    # Default (xmltodict) backend via CLI -o
    output_content, stderr = run_yaplon_command(
        ["j2x"], input_content=raw_json, input_suffix=".json", output_suffix=".xml"
    )
    assert stderr == ""
    root_el = ET.fromstring(output_content.strip())
    assert root_el.findtext("message") == payload["message"]
    assert root_el.find("nested").findtext("expr") == "a & b"

    # dict2xml (-t) backend via CLI -o
    tag_output, tag_stderr = run_yaplon_command(
        ["j2x", "-t", "wrapper"],
        input_content=raw_json,
        input_suffix=".json",
        output_suffix=".xml",
    )
    assert tag_stderr == ""
    tag_root = ET.fromstring(tag_output.strip())
    assert tag_root.tag == "wrapper"
    assert tag_root.findtext("message") == payload["message"]
    assert tag_root.find("nested").findtext("expr") == "a & b"
