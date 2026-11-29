from .test_api import fpt  # noqa: F401  the Mockgun fixture


# A page with two layouts, trimmed from a real PageSetting; names and ids are made up.
CANVAS_PAGE = {
    "type": "SG.Widget.Canvas.Page",
    "settings": {"layouts": [{"name": "layout_1", "display_name": "Shots"},
                             {"name": "layout_0", "display_name": "Assets"}]},
    "children": {
        "layout_0": {"settings": {"entity_type": "Asset", "filters": {"logical_operator": "and", "conditions": [
            {"logical_operator": "and", "conditions": [
                {"path": "project", "relation": "is", "values": [{"type": "Project", "id": 7, "name": "Demo"}],
                 "active": "true"}]}]}},
                     "children": {"list_content": {"settings": {"columns": ["code", "image"]}}}},
        "layout_1": {
            "settings": {
                "entity_type": "Shot",
                "filters": {"logical_operator": "and", "filter_name": "Complex", "selected": True, "conditions": [
                    {"logical_operator": "and", "top_level_project_filter": True, "conditions": [
                        {"path": "project", "relation": "is", "values": [{"type": "Project", "id": 7, "name": "Demo"}],
                         "active": "true", "top_level_project_filter": True}]},
                    {"logical_operator": "or", "conditions": [
                        {"path": "sg_cut_duration", "relation": "is", "values": [""], "active": "true"},
                        {"path": "sg_key_shot", "relation": "is_not", "values": [False], "active": "true"},
                        {"path": "sg_head_in", "relation": "greater_than", "values": [1], "active": "false"},
                        {"path": "tasks.Task.created_by", "relation": "is", "values": [
                            {"type": "HumanUser", "id": 0, "name": "Current Person", "valid": "parent_entity_token"}],
                         "active": "true"}]}]},
                "filter_panel_main_entity_type_settings": {
                    "panel_filters": {"logical_operator": "and", "conditions": [
                        {"logical_operator": "or", "conditions": [
                            {"path": "sg_sequence", "relation": "is",
                             "values": [{"type": "Sequence", "id": 60, "name": "ALW", "valid": "valid"}]}]}]},
                    "page_saved_filters": [
                        {"logical_operator": "and", "filter_name": "NA", "selected": False, "conditions": [
                            {"logical_operator": "and", "conditions": [
                                {"path": "sg_status_list", "relation": "is", "values": ["na"], "active": "true"}]}]}]}},
            "children": {"list_content": {"settings": {"columns": ["code", "sg_sequence"]}}}}}}


def test_page_layouts(fpt):
    """Each layout by its name, every filter in find() form."""
    user = {"type": "HumanUser", "id": 42}
    layouts = fpt._page_layouts(CANVAS_PAGE, user)
    shots = layouts["Shots"]
    assert shots["entity_type"] == "Shot" and shots["columns"] == ["code", "sg_sequence"]
    assert shots["default_filter_name"] == "Complex" and list(shots["filters"]) == ["Complex", "NA"]
    assert shots["filters"]["Complex"] == [
        ["project", "is", {"type": "Project", "id": 7}],
        {"filter_operator": "any", "filters": [
            ["sg_cut_duration", "is", None],     # "" is "is empty"
            ["sg_key_shot", "is_not", False],    # a False value is kept
            ["tasks.Task.created_by", "is", user]]}]  # the inactive head_in condition is left out
    assert shots["filters"]["NA"] == [{"filter_operator": "all", "filters": [["sg_status_list", "is", "na"]]}]
    assert shots["direct_filter"] == [{"filter_operator": "any", "filters": [
        ["sg_sequence", "is", {"type": "Sequence", "id": 60}]]}]
    # as the page is saved: the saved filter and the direct filter
    assert shots["default_filter"] == shots["filters"]["Complex"] + shots["direct_filter"]
    assets = layouts["Assets"]
    assert assets["default_filter_name"] is None and assets["filters"] == {} and assets["direct_filter"] is None
    # a filter that is not saved under a name is still the default filter
    assert assets["default_filter"] == [
        {"filter_operator": "all", "filters": [["project", "is", {"type": "Project", "id": 7}]]}]


def test_page_layouts_without_user_leaves_current_person_out(fpt):
    complex_filter = fpt._page_layouts(CANVAS_PAGE)["Shots"]["filters"]["Complex"]
    assert len(complex_filter[1]["filters"]) == 2


def test_logged_in_user_stands_for_me(fpt):
    """A query field's "Me" and a page filter's "Current Person" become the connection's logged_in_user."""
    me = {"type": "Task", "id": 0, "name": "Me", "valid": "logged_in_user_token"}
    condition = {"path": "task_assignees", "relation": "is", "values": [me]}
    shot = {"type": "Shot", "id": 1}
    fpt.logged_in_user = None
    assert fpt._create_filter_array(condition, shot) is None  # left out, as before
    fpt.logged_in_user = {"type": "HumanUser", "id": 42}
    try:
        assert fpt._create_filter_array(condition, shot) == ["task_assignees", "is", {"type": "HumanUser", "id": 42}]
        fpt.find_one = lambda *args, **kwargs: {"settings_json": CANVAS_PAGE}  # page_layouts without a user given
        complex_filter = fpt.page_layouts(1)["Shots"]["filters"]["Complex"]
        assert ["tasks.Task.created_by", "is", fpt.logged_in_user] in complex_filter[1]["filters"]
    finally:
        fpt.logged_in_user = None
        del fpt.find_one
