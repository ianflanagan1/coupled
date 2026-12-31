from coupled.core.settings import (
    FILE,
    REGISTRY_FILE,
    ROOT_FILE,
    Invalid,
    MarkerMessage,
    Read,
    Settings,
    Version,
    one_file,
    settings,
    without_file,
)

WHERE = ".config/coupled.toml"
OFF = MarkerMessage(pointer=False, relations=False)


NOT_A_REGISTRY = Invalid(
    f"registry-file in {WHERE} must be the path of a file inside the repository.", ()
)


EVERY: dict[str, object] = {
    "paths-whose-markers-are-ignored": [],
    "registry-file": REGISTRY_FILE,
    "markers-show-relations": False,
    "markers-point-to-registry": False,
}


def read(changes: dict[str, object]) -> Read:
    """A file with every setting, changed as changes says."""
    return Read(Version.V2, EVERY | changes, WHERE)


IN_BOTH = Invalid(f"There are settings in both {FILE} and {ROOT_FILE}: keep one of them.", ())


def test_the_settings_file_is_the_one_in_config_when_only_it_is_there() -> None:
    assert one_file(read({}), None) == read({})


def test_the_settings_file_is_the_one_at_the_root_when_only_it_is_there() -> None:
    assert one_file(None, read({})) == read({})


def test_a_repository_with_neither_settings_file_has_none() -> None:
    assert one_file(None, None) is None


def test_settings_files_in_both_places_are_invalid() -> None:
    assert one_file(read({}), read({})) == IN_BOTH


def test_settings_files_in_both_places_are_invalid_even_when_one_cannot_be_read() -> None:
    invalid = Invalid("No version in " + WHERE + ".", ("Add version = 2.",))
    assert one_file(invalid, read({})) == IN_BOTH
    assert one_file(read({}), invalid) == IN_BOTH


def test_with_no_settings_file_markers_are_looked_for_everywhere() -> None:
    assert settings(None) == without_file() == Settings([], REGISTRY_FILE, OFF)


def test_a_file_can_exclude_nothing() -> None:
    assert settings(read({})) == Settings([], REGISTRY_FILE, OFF)


def test_the_paths_whose_markers_are_ignored_are_the_excludes() -> None:
    found = settings(read({"paths-whose-markers-are-ignored": ["README.md", "tests"]}))
    assert found == Settings(["README.md", "tests"], REGISTRY_FILE, OFF)


def test_version_1_with_its_shorter_name_is_still_read() -> None:
    table = {
        name: value for name, value in EVERY.items() if name != "paths-whose-markers-are-ignored"
    }
    found = settings(Read(Version.V1, table | {"exclude": ["tests"]}, WHERE))
    assert found == Settings(["tests"], REGISTRY_FILE, OFF)


def test_a_trailing_slash_on_an_excluded_path_is_dropped() -> None:
    assert settings(read({"paths-whose-markers-are-ignored": ["docs/"]})) == Settings(
        ["docs"], REGISTRY_FILE, OFF
    )


def test_a_file_that_cannot_be_read_stays_invalid() -> None:
    invalid = Invalid("No version in " + WHERE + ".", ("Add version = 2.",))
    assert settings(invalid) == invalid


def test_a_setting_the_lint_does_not_know_is_invalid() -> None:
    found = settings(read({"paths-whose-markers-are-ignored": [], "skip": [], "also": 1}))
    assert found == Invalid(f"Unknown settings in {WHERE}: also, skip.", ())


def test_ignored_paths_that_are_not_a_list_is_invalid() -> None:
    found = settings(read({"paths-whose-markers-are-ignored": "tests"}))
    assert found == Invalid(
        f"paths-whose-markers-are-ignored in {WHERE} must be a list of paths.", ()
    )


def test_an_excluded_path_that_is_not_text_is_invalid() -> None:
    found = settings(read({"paths-whose-markers-are-ignored": ["tests", 3]}))
    assert found == Invalid(
        f"paths-whose-markers-are-ignored in {WHERE} must be a list of paths.", ()
    )


def test_an_empty_excluded_path_is_invalid() -> None:
    found = settings(read({"paths-whose-markers-are-ignored": [""]}))
    assert found == Invalid(
        f"paths-whose-markers-are-ignored in {WHERE} must be a list of paths.", ()
    )


def test_a_setting_left_out_is_named() -> None:
    for name in EVERY:
        kept = {key: value for key, value in EVERY.items() if key != name}
        assert settings(Read(Version.V2, kept, WHERE)) == Invalid(
            f"{WHERE} doesn't set {name}: every setting is required.", ()
        )


def test_the_path_under_registry_is_the_registry() -> None:
    found = settings(read({"registry-file": ".config/coupled-registry.toml"}))
    assert found == Settings([], ".config/coupled-registry.toml", OFF)


def test_a_registry_that_is_not_text_is_invalid() -> None:
    assert settings(read({"registry-file": 3})) == NOT_A_REGISTRY


def test_an_empty_registry_is_invalid() -> None:
    assert settings(read({"registry-file": ""})) == NOT_A_REGISTRY


def test_a_registry_given_by_an_absolute_path_is_invalid() -> None:
    assert settings(read({"registry-file": "/etc/coupled.toml"})) == NOT_A_REGISTRY


def test_a_registry_outside_the_repository_is_invalid() -> None:
    assert settings(read({"registry-file": "../coupled.toml"})) == NOT_A_REGISTRY
    assert settings(read({"registry-file": "config/../../coupled.toml"})) == NOT_A_REGISTRY


def test_a_registry_that_names_a_directory_is_invalid() -> None:
    assert settings(read({"registry-file": "config/"})) == NOT_A_REGISTRY


def test_markers_show_relations_and_markers_point_to_registry_are_each_turned_on_on_their_own() -> (
    None
):
    for pointer in (False, True):
        for relations in (False, True):
            found = settings(
                read({"markers-point-to-registry": pointer, "markers-show-relations": relations})
            )
            wanted = MarkerMessage(pointer=pointer, relations=relations)
            assert found == Settings([], REGISTRY_FILE, wanted)


def test_a_marker_message_setting_that_is_not_true_or_false_is_invalid() -> None:
    for name in ("markers-point-to-registry", "markers-show-relations"):
        for written in ("yes", 1):
            found = settings(read({name: written}))
            assert found == Invalid(f"{name} in {WHERE} must be true or false.", ())
