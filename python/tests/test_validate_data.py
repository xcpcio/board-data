import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from validate_data import collect_file_issues
from xcpcio.types import Contest, Organizations, Submissions, Teams

GROUP_FLAGS = (
    "official",
    "unofficial",
    "girl",
    "undergraduate",
    "vocational",
    "junior",
    "xiangtan",
    "jiangsu",
    "invite",
    "group_a",
    "group_b",
    "xx",
    "highschool",
    "gaozhi",
    "girls",
)


def write_json(tmp_path: Path, name: str, data) -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(data))
    return path


def locations(issues) -> list[str]:
    return [issue.location for issue in issues]


def test_accepts_known_legacy_team_fields(tmp_path):
    path = write_json(
        tmp_path,
        "team.json",
        [
            {
                "id": "t1",
                "team_name": "Team 1",
                "coaches": "Coach",
                "group": ["official", "girl", "undergraduate"],
            }
        ],
    )

    assert collect_file_issues(path, Teams, None) == []


def test_rejects_legacy_team_id_field(tmp_path):
    path = write_json(tmp_path, "team.json", [{"team_id": "t1"}])

    issues = collect_file_issues(path, Teams, None)

    assert locations(issues) == ["[0].team_id"]
    assert 'unknown field "team_id"' in issues[0].message


def test_rejects_legacy_coach_field(tmp_path):
    path = write_json(tmp_path, "team.json", [{"id": "t1", "coach": "Coach"}])

    issues = collect_file_issues(path, Teams, None)

    assert locations(issues) == ["[0].coach"]
    assert 'did you mean "coaches"' in issues[0].message


def test_accepts_group_values(tmp_path):
    path = write_json(
        tmp_path,
        "team.json",
        [{"id": "t1", "group": ["official", "girl", "undergraduate"]}],
    )

    assert collect_file_issues(path, Teams, None) == []


@pytest.mark.parametrize("flag", GROUP_FLAGS)
def test_rejects_legacy_group_flags(tmp_path, flag):
    path = write_json(tmp_path, "team.json", [{"id": "t1", flag: 1}])

    issues = collect_file_issues(path, Teams, None)

    assert locations(issues) == [f"[0].{flag}"]
    assert f'unknown field "{flag}"' in issues[0].message


def test_rejects_unknown_team_field(tmp_path):
    path = write_json(tmp_path, "team.json", [{"id": "t1", "teamid": "t1"}])

    issues = collect_file_issues(path, Teams, None)

    assert locations(issues) == ["[0].teamid"]
    assert 'unknown field "teamid"' in issues[0].message
    assert issues[0].line == 1


def test_rejects_unknown_nested_option(tmp_path):
    path = write_json(
        tmp_path,
        "config.json",
        {"contest_name": "Test", "options": {"enable_organisation": True}},
    )

    issues = collect_file_issues(path, Contest, None)

    assert locations(issues) == ["options.enable_organisation"]
    assert 'did you mean "enable_organization"' in issues[0].message


def test_rejects_unknown_field_in_list_item(tmp_path):
    path = write_json(
        tmp_path,
        "config.json",
        {"contest_name": "Test", "problems": [{"id": "0", "label": "A", "ballon_color": {}}]},
    )

    issues = collect_file_issues(path, Contest, None)

    assert locations(issues) == ["problems[0].ballon_color"]
    assert 'did you mean "balloon_color"' in issues[0].message


def test_rejects_unknown_field_in_nested_model(tmp_path):
    path = write_json(
        tmp_path,
        "organizations.json",
        [{"id": "o1", "name": "Org", "logo": {"url": "logo.png", "widht": 32}}],
    )

    issues = collect_file_issues(path, Organizations, None)

    assert locations(issues) == ["[0].logo.widht"]
    assert 'did you mean "width"' in issues[0].message


def test_accepts_known_legacy_contest_fields(tmp_path):
    path = write_json(
        tmp_path,
        "config.json",
        {
            "contest_name": "Test",
            "link": {"homepage": "https://example.com"},
        },
    )

    assert collect_file_issues(path, Contest, None) == []


def test_rejects_legacy_problem_quantity_field(tmp_path):
    path = write_json(tmp_path, "config.json", {"contest_name": "Test", "problem_quantity": 3})

    issues = collect_file_issues(path, Contest, None)

    assert locations(issues) == ["problem_quantity"]
    assert 'did you mean "problem_id"' in issues[0].message


def test_rejects_unknown_contest_field(tmp_path):
    path = write_json(tmp_path, "config.json", {"contest_name": "Test", "problem_qty": 3})

    issues = collect_file_issues(path, Contest, None)

    assert locations(issues) == ["problem_qty"]
    assert 'did you mean "problem_id"' in issues[0].message


def test_accepts_arbitrary_dict_keys(tmp_path):
    path = write_json(
        tmp_path,
        "config.json",
        {
            "contest_name": "Test",
            "group": {"custom": "Custom group"},
            "status_time_display": {"whatever": True},
        },
    )

    assert collect_file_issues(path, Contest, None) == []


def test_accepts_submission_id_field(tmp_path):
    path = write_json(
        tmp_path,
        "run.json",
        [{"id": "s1", "team_id": "t1", "problem_id": "0", "timestamp": 1}],
    )

    assert collect_file_issues(path, Submissions, None) == []


def test_rejects_legacy_submission_id_field(tmp_path):
    path = write_json(tmp_path, "run.json", [{"submission_id": "s1", "team_id": "t1"}])

    issues = collect_file_issues(path, Submissions, None)

    assert locations(issues) == ["[0].submission_id"]
    assert 'unknown field "submission_id"' in issues[0].message


def test_rejects_unknown_submission_field(tmp_path):
    path = write_json(tmp_path, "run.json", [{"id": "s1", "team": "t1"}])

    issues = collect_file_issues(path, Submissions, None)

    assert locations(issues) == ["[0].team"]


def test_limits_reported_unknown_fields(tmp_path):
    path = write_json(tmp_path, "team.json", [{"id": "t1", "foo": 1, "bar": 2}])

    issues = collect_file_issues(path, Teams, 1)

    assert locations(issues) == ["[0].foo", "<summary>"]
    assert issues[1].message == "1 more error(s) hidden; use --all-errors to show all"
