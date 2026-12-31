from data_review.yaml_subset import load


def test_reads_nested_block_mappings_and_sequences():
    text = "version: 2\nmodels:\n  - name: orders\n    columns:\n      - name: id\n        tests:\n          - unique\n"
    assert load(text) == {"version": "2", "models": [{"name": "orders", "columns": [{"name": "id", "tests": ["unique"]}]}]}


def test_reads_sequences_at_the_same_column_as_their_key():
    text = "models:\n- name: orders\n  columns:\n  - name: id\n- name: customers\n"
    assert load(text) == {"models": [{"name": "orders", "columns": [{"name": "id"}]}, {"name": "customers"}]}


def test_reads_flow_collections_and_scalars():
    text = "tests: [unique, {accepted_values: {values: ['a', 'it''s']}}]\nconfig: {contract: {enforced: true}}\nempty:\nnone: ~\n"
    assert load(text) == {
        "tests": ["unique", {"accepted_values": {"values": ["a", "it's"]}}],
        "config": {"contract": {"enforced": True}},
        "empty": None,
        "none": None,
    }


def test_reads_flow_sequences_spanning_lines():
    assert load("tests: [\n  unique,\n  not_null\n]\n") == {"tests": ["unique", "not_null"]}


def test_reads_quoted_and_commented_values():
    text = 'a: "note: \\"quoted\\""  # trailing\nb: \'#not a comment\'\nc: plain # comment\n# full line\n'
    assert load(text) == {"a": 'note: "quoted"', "b": "#not a comment", "c": "plain"}


def test_reads_block_and_multi_line_plain_scalars():
    text = "literal: |\n  line one\n  line two\nfolded: >-\n  joined\n  words\n\n  next\nplain: first\n  second\nafter: x\n"
    assert load(text) == {"literal": "line one\nline two\n", "folded": "joined words\nnext", "plain": "first second", "after": "x"}


def test_unterminated_flow_value_is_kept_as_text():
    assert load("value: [a, b\n") == {"value": "[a, b"}


def test_empty_document_is_none():
    assert load("# only a comment\n\n") is None
