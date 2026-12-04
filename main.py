"""Assignment tracker: a Drafter website for tracking due dates and workload.

You enter each assignment with a course, due date, and estimated minutes.
The site then shows what is overdue and how much work remains.
"""
from drafter import *
from datetime import date
"""
ADVANCED TECHNIQUE: importing the "date" class from
Python's built-in datetime module. It is used only in get_today(), to find
today's date so that we can flag overdue assignments.
"""
ALL_COURSES = "All"
DEFAULT_USERNAME = "Student"


@dataclass
class Assignment:
    """One piece of work that has a course, a due date, and a time estimate."""
    title: str
    course: str
    due_date: str  # Always written YYYY-MM-DD, so text order is date order
    minutes_estimated: int
    high_priority: bool
    done: bool


@dataclass
class State:
    """Everything the website remembers between pages."""
    assignments: list[Assignment]
    username: str
    current_filter: str
    total_completed: int


def get_today() -> str:
    """Return today's date as text in YYYY-MM-DD form."""
    return date.today().isoformat()


def is_valid_date(text: str) -> bool:
    """Check that text looks like a real YYYY-MM-DD date, e.g. 2026-11-20."""
    if len(text) != 10:
        return False
    if text[4] != "-" or text[7] != "-":
        return False
    year, month, day = text[0:4], text[5:7], text[8:10]
    if not (year.isdigit() and month.isdigit() and day.isdigit()):
        return False
    return 1 <= int(month) <= 12 and 1 <= int(day) <= 31


def is_valid_minutes(text: str) -> bool:
    """Check that text is a whole number of minutes greater than zero."""
    cleaned = text.strip()
    return cleaned.isdigit() and int(cleaned) > 0


def format_minutes(minutes: int) -> str:
    """Show minutes as hours and minutes, e.g. 90 becomes '1 hr 30 min'."""
    hours = minutes // 60
    leftover = minutes % 60
    if hours == 0:
        return f"{leftover} min"
    if leftover == 0:
        return f"{hours} hr"
    return f"{hours} hr {leftover} min"


def clean_course(course: str) -> str:
    """Tidy a typed course name so 'cisc106 ' and 'CISC106' match."""
    return course.strip().upper()


def get_course_names(assignments: list[Assignment]) -> list[str]:
    """Return each course that has an assignment, with no repeats."""
    courses = []
    for assignment in assignments:
        if assignment.course not in courses:
            courses.append(assignment.course)
    return courses


def find_assignment_index(assignments: list[Assignment], title: str) -> int:
    """Return the position of the assignment with this title, or -1."""
    for position, assignment in enumerate(assignments):
        if assignment.title == title:
            return position
    return -1


def check_assignment_fields(course: str, due_date: str, minutes: str) -> str:
    """Return a message about the course, date, or minutes, or ''."""
    if course.strip() == "":
        return "Please enter a course."
    if not is_valid_date(due_date.strip()):
        return "The due date must look like 2026-11-20."
    if not is_valid_minutes(minutes):
        return "Minutes must be a whole number greater than 0."
    return ""


def check_new_assignment(assignments: list[Assignment], title: str,
                         course: str, due_date: str, minutes: str) -> str:
    """Return a message describing what is wrong with the form, or ''."""
    if title.strip() == "":
        return "Please enter a title."
    if find_assignment_index(assignments, title.strip()) != -1:
        return "You already have an assignment with that title."
    return check_assignment_fields(course, due_date, minutes)


def is_overdue(assignment: Assignment, today: str) -> bool:
    """An assignment is overdue if it is not done and its date has passed."""
    return not assignment.done and assignment.due_date < today


def count_overdue(assignments: list[Assignment], today: str) -> int:
    """Count how many assignments are overdue."""
    total = 0
    for assignment in assignments:
        if is_overdue(assignment, today):
            total += 1
    return total


def count_done(assignments: list[Assignment]) -> int:
    """Count how many assignments are finished."""
    total = 0
    for assignment in assignments:
        if assignment.done:
            total += 1
    return total


def total_minutes_remaining(assignments: list[Assignment]) -> int:
    """Add up the estimated minutes of every assignment that is not done."""
    total = 0
    for assignment in assignments:
        if not assignment.done:
            total += assignment.minutes_estimated
    return total


def matches_filter(assignment: Assignment, current_filter: str) -> bool:
    """Decide whether an assignment should be shown for the chosen course."""
    if current_filter == ALL_COURSES:
        return True
    return assignment.course == current_filter


def get_due_date(assignment: Assignment) -> str:
    """Return the due date of an assignment (used for sorting)."""
    return assignment.due_date


def sort_by_due_date(assignments: list[Assignment]) -> list[Assignment]:
    """Return a new list ordered from the earliest due date to the latest.
    """
    return sorted(assignments, key=get_due_date)


def get_status(assignment: Assignment, today: str) -> str:
    """Return the status text shown in the table for one assignment."""
    if assignment.done:
        return "Done"
    if is_overdue(assignment, today):
        return "OVERDUE"
    return "To do"


def make_table_row(assignment: Assignment, today: str) -> list:
    """Build one table row: details, a Mark done button, and an Edit button."""
    title = assignment.title
    if assignment.high_priority:
        title = title + " (high priority)"
    if assignment.done:
        action = ""
    else:
        action = Button("Mark done", mark_done,
                        [Argument("title", assignment.title)])
    edit = Button("Edit", edit_page, [Argument("title", assignment.title)])
    return [title, assignment.course, assignment.due_date,
            format_minutes(assignment.minutes_estimated),
            get_status(assignment, today), action, edit]


def make_error_page(state: State, message: str, retry_button: Button) -> Page:
    """Build the page shown when a form has a mistake in it."""
    return Page(state, [
        Header("Could not save that assignment", 1),
        message,
        retry_button,
        Button("Home", index),
    ])


@route
def index(state: State) -> Page:
    """Dashboard: time left, overdue warning, and links to every page."""
    overdue = count_overdue(state.assignments, get_today())
    minutes_left = total_minutes_remaining(state.assignments)
    if overdue > 0:
        warning = f"Warning: {overdue} assignment(s) are overdue!"
    else:
        warning = "Nothing is overdue."
    return Page(state, [
        Header(f"Assignment tracker for {state.username}", 1),
        f"Work left: {format_minutes(minutes_left)}",
        warning,
        f"Assignments finished: {state.total_completed}",
        Button("Add assignment", add_page),
        Button("View all assignments", list_page),
        Button("Summary", summary_page),
        Button("Settings", settings_page),
    ])


@route
def add_page(state: State) -> Page:
    """Form for entering a new assignment."""
    return Page(state, [
        Header("Add an assignment", 1),
        "Title",
        TextBox("title", ""),
        "Course",
        TextBox("course", ""),
        "Due date (YYYY-MM-DD)",
        TextBox("due_date", get_today()),
        "Minutes estimated (60 = 1 hour)",
        TextBox("minutes", "60"),
        CheckBox("high_priority", False),
        "High priority",
        Button("Submit", add_assignment),
        Button("Home", index),
    ])


@route
def add_assignment(state: State, title: str, course: str, due_date: str,
                   minutes: str, high_priority: bool) -> Page:
    """Check the form, then add the new assignment to the list."""
    error = check_new_assignment(state.assignments, title, course, due_date,
                                 minutes)
    if error != "":
        return make_error_page(state, error, Button("Try again", add_page))
    state.assignments.append(Assignment(title.strip(), clean_course(course),
                                        due_date.strip(),
                                        int(minutes.strip()),
                                        high_priority, False))
    return list_page(state)


@route
def list_page(state: State) -> Page:
    """Show assignments (earliest due first) for the chosen course."""
    today = get_today()
    rows = []
    for assignment in sort_by_due_date(state.assignments):
        if matches_filter(assignment, state.current_filter):
            rows.append(make_table_row(assignment, today))
    content = [
        Header("All assignments", 1),
        "Show course:",
        SelectBox("course", [ALL_COURSES] + get_course_names(
            state.assignments), state.current_filter),
        Button("Apply filter", set_filter),
    ]
    if len(rows) == 0:
        content.append("No assignments to show.")
    else:
        content.append(Table(rows, header=["Title", "Course", "Due",
                                           "Time", "Status", "", ""]))
    content.append(Button("Home", index))
    return Page(state, content)


@route
def set_filter(state: State, course: str) -> Page:
    """Remember which course the list should show."""
    state.current_filter = course
    return list_page(state)


@route
def mark_done(state: State, title: str) -> Page:
    """Mark one assignment as finished and count it."""
    position = find_assignment_index(state.assignments, title)
    if position != -1 and not state.assignments[position].done:
        state.assignments[position].done = True
        state.total_completed += 1
    return list_page(state)


@route
def edit_page(state: State, title: str) -> Page:
    """Form for changing an assignment (its title stays the same)."""
    position = find_assignment_index(state.assignments, title)
    if position == -1:
        return list_page(state)
    assignment = state.assignments[position]
    return Page(state, [
        Header("Edit assignment", 1),
        f"Title: {assignment.title}",
        "Course",
        TextBox("course", assignment.course),
        "Due date (YYYY-MM-DD)",
        TextBox("due_date", assignment.due_date),
        "Minutes estimated (60 = 1 hour)",
        TextBox("minutes", str(assignment.minutes_estimated)),
        CheckBox("high_priority", assignment.high_priority),
        "High priority",
        Button("Save changes", save_edit, [Argument("title", title)]),
        Button("Cancel", list_page),
    ])


@route
def save_edit(state: State, title: str, course: str, due_date: str,
              minutes: str, high_priority: bool) -> Page:
    """Check the edit form, then update the assignment."""
    position = find_assignment_index(state.assignments, title)
    if position == -1:
        return list_page(state)
    error = check_assignment_fields(course, due_date, minutes)
    if error != "":
        retry = Button("Try again", edit_page, [Argument("title", title)])
        return make_error_page(state, error, retry)
    assignment = state.assignments[position]
    assignment.course = clean_course(course)
    assignment.due_date = due_date.strip()
    assignment.minutes_estimated = int(minutes.strip())
    assignment.high_priority = high_priority
    # If no assignment is left in the course being shown, show all again.
    courses = [ALL_COURSES] + get_course_names(state.assignments)
    if state.current_filter not in courses:
        state.current_filter = ALL_COURSES
    return list_page(state)


@route
def summary_page(state: State) -> Page:
    """Totals for the whole list: time left, to-do count, overdue, done."""
    total = len(state.assignments)
    to_do = total - count_done(state.assignments)
    minutes_left = total_minutes_remaining(state.assignments)
    content = [
        Header("Summary", 1),
        f"Work left: {format_minutes(minutes_left)}",
        f"Assignments still to do: {to_do}",
        f"Overdue: {count_overdue(state.assignments, get_today())}",
        f"Finished: {state.total_completed} of {total}",
    ]
    if total > 0:
        content.append(ProgressBar(state.total_completed, total))
    content.append(Button("Home", index))
    return Page(state, content)


@route
def settings_page(state: State) -> Page:
    """Form for changing the name shown on the dashboard."""
    return Page(state, [
        Header("Settings", 1),
        "Your name",
        TextBox("new_name", state.username),
        Button("Save", save_settings),
        Button("Home", index),
    ])


@route
def save_settings(state: State, new_name: str) -> Page:
    """Save the new name (a blank name is ignored) and go home."""
    if new_name.strip() != "":
        state.username = new_name.strip()
    return index(state)


# ---------------------------------------------------------------------------
# Unit tests. They run every time the program starts, and only failures print.
# get_today() depends on the real date, so the tests use a date far in the
# past (always overdue) and one far in the future (never overdue).
# ---------------------------------------------------------------------------

set_assertion_defaults(report_success=False, exact_strings=True)

PAST = "2000-01-01"
FUTURE = "2999-12-31"


def make_assignment(title: str = "HW", course: str = "CISC106",
                    due: str = FUTURE, minutes: int = 120,
                    done: bool = False) -> Assignment:
    """Build an Assignment with sensible defaults for the tests."""
    return Assignment(title, course, due, minutes, False, done)


def make_state(assignments: list[Assignment]) -> State:
    """Build a State holding these assignments, for the tests."""
    return State(assignments, "Quinn", ALL_COURSES, 0)


# Helper functions
assert_equal(is_valid_date("2026-11-20"), True)
assert_equal(is_valid_date("11-20-2026"), False)
assert_equal(is_valid_date("2026-13-01"), False)
assert_equal(is_valid_minutes("90"), True)
assert_equal(is_valid_minutes("0"), False)
assert_equal(is_valid_minutes("abc"), False)
assert_equal(format_minutes(45), "45 min")
assert_equal(format_minutes(60), "1 hr")
assert_equal(format_minutes(150), "2 hr 30 min")
assert_equal(clean_course("  cisc106 "), "CISC106")
assert_equal(get_course_names([make_assignment("A", course="MATH232"),
                               make_assignment("B"),
                               make_assignment("C", course="MATH232")]),
             ["MATH232", "CISC106"])
assert_equal(find_assignment_index(
    [make_assignment("A"), make_assignment("B")], "B"), 1)
assert_equal(find_assignment_index([], "A"), -1)
assert_equal(check_assignment_fields("CISC106", FUTURE, "30"), "")
assert_equal(check_assignment_fields("", FUTURE, "30"),
             "Please enter a course.")
assert_equal(check_assignment_fields("CISC106", "soon", "30"),
             "The due date must look like 2026-11-20.")
assert_equal(check_assignment_fields("CISC106", FUTURE, "0"),
             "Minutes must be a whole number greater than 0.")
assert_equal(check_new_assignment([], " ", "CISC106", FUTURE, "30"),
             "Please enter a title.")
assert_equal(check_new_assignment([make_assignment("HW")], "HW", "CISC106",
                                  FUTURE, "30"),
             "You already have an assignment with that title.")
assert_equal(is_overdue(make_assignment(due=PAST), "2026-11-12"), True)
assert_equal(is_overdue(make_assignment(due=PAST, done=True), "2026-11-12"),
             False)
assert_equal(is_overdue(make_assignment(due=FUTURE), "2026-11-12"), False)
mixed = [make_assignment("A", due=PAST, minutes=150),
         make_assignment("B", minutes=45, done=True),
         make_assignment("C", minutes=30)]
assert_equal(count_overdue(mixed, "2026-11-12"), 1)
assert_equal(count_done(mixed), 1)
assert_equal(total_minutes_remaining(mixed), 180)
assert_equal(total_minutes_remaining([]), 0)
assert_equal(matches_filter(make_assignment(course="MATH232"), ALL_COURSES),
             True)
assert_equal(matches_filter(make_assignment(course="MATH232"), "MATH232"),
             True)
assert_equal(matches_filter(make_assignment(course="MATH232"), "CISC106"),
             False)
late_item = make_assignment("late", due="2026-12-01")
early_item = make_assignment("early", due="2026-11-01")
assert_equal(sort_by_due_date([late_item, early_item]),
             [early_item, late_item])
assert_equal(get_status(make_assignment(done=True), "2026-11-12"), "Done")
assert_equal(get_status(make_assignment(due=PAST), "2026-11-12"), "OVERDUE")
assert_equal(get_status(make_assignment(due=FUTURE), "2026-11-12"), "To do")

# index
overdue_state = make_state([make_assignment("A", due=PAST, minutes=180)])
assert_equal(index(overdue_state).content[1:3],
             ["Work left: 3 hr", "Warning: 1 assignment(s) are overdue!"])
assert_equal(index(make_state([])).content[1:3],
             ["Work left: 0 min", "Nothing is overdue."])

# add_page
add_content = add_page(make_state([])).content
assert_equal(add_content[4], TextBox("course", ""))
assert_equal(add_content[8], TextBox("minutes", "60"))

# add_assignment
added = add_assignment(make_state([]), "  Essay ", " meeg102 ", FUTURE, "150",
                       True)
assert_equal(added.state.assignments,
             [Assignment("Essay", "MEEG102", FUTURE, 150, True, False)])
assert_equal(add_assignment(make_state([]), "", "CISC106", FUTURE, "30",
                            False).content[1], "Please enter a title.")
assert_equal(add_assignment(make_state([make_assignment("HW")]), "HW",
                            "CISC106", FUTURE, "30", False).content[1],
             "You already have an assignment with that title.")
assert_equal(add_assignment(make_state([]), "HW", "CISC106", FUTURE, "0",
                            False).state.assignments, [])

# list_page
assert_equal(list_page(make_state([])).content[4], "No assignments to show.")
filter_state = make_state([make_assignment("Math", course="MATH232"),
                           make_assignment("Code")])
filter_state.current_filter = "MATH232"
math_row = ["Math", "MATH232", FUTURE, "2 hr", "To do",
            Button("Mark done", mark_done, [Argument("title", "Math")]),
            Button("Edit", edit_page, [Argument("title", "Math")])]
assert_equal(list_page(filter_state).content[4],
             Table([math_row], header=["Title", "Course", "Due", "Time",
                                       "Status", "", ""]))

# set_filter
assert_equal(set_filter(make_state([make_assignment("HW", course="PHYS227")]),
                        "PHYS227").state.current_filter, "PHYS227")

# mark_done
marked = mark_done(make_state([make_assignment("HW")]), "HW").state
assert_equal(marked.assignments[0].done, True)
assert_equal(marked.total_completed, 1)
assert_equal(mark_done(marked, "HW").state.total_completed, 1)
assert_equal(mark_done(make_state([make_assignment("HW")]),
                       "Nope").state.total_completed, 0)

# edit_page
edit_content = edit_page(make_state(
    [make_assignment("HW", course="MATH232", minutes=90)]), "HW").content
assert_equal(edit_content[1], "Title: HW")
assert_equal(edit_content[3], TextBox("course", "MATH232"))
assert_equal(edit_content[7], TextBox("minutes", "90"))
assert_equal(edit_page(make_state([]), "Nope").content[0],
             Header("All assignments", 1))

# save_edit
edited = save_edit(make_state([make_assignment("HW")]), "HW", " math232 ",
                   "2999-01-01", "45", True).state
assert_equal(edited.assignments,
             [Assignment("HW", "MATH232", "2999-01-01", 45, True, False)])
reset_state = make_state([make_assignment("HW")])
reset_state.current_filter = "CISC106"
assert_equal(save_edit(reset_state, "HW", "MATH232", FUTURE, "120",
                       False).state.current_filter, ALL_COURSES)
assert_equal(save_edit(make_state([make_assignment("HW")]), "HW", "", FUTURE,
                       "30", False).content[1], "Please enter a course.")
assert_equal(save_edit(make_state([]), "Nope", "CISC106", FUTURE, "30",
                       False).content[0], Header("All assignments", 1))

# summary_page
summary_state = State([make_assignment("A", minutes=120),
                       make_assignment("B", minutes=60, done=True)],
                      "Quinn", ALL_COURSES, 1)
assert_equal(summary_page(summary_state).content[1:5],
             ["Work left: 2 hr", "Assignments still to do: 1", "Overdue: 0",
              "Finished: 1 of 2"])
assert_equal(summary_page(make_state([])).content[4], "Finished: 0 of 0")

# settings_page
assert_equal(settings_page(make_state([])).content[2],
             TextBox("new_name", "Quinn"))

# save_settings
assert_equal(save_settings(make_state([]), "  Alex ").state.username, "Alex")
assert_equal(save_settings(make_state([]), "   ").state.username, "Quinn")


set_website_title("Assignment Tracker")
set_site_information(
    author="Quinn Doyen",
    description="Track assignments, due dates, and how much work is left.",
    sources=["Drafter documentation"],
    planning="planning_document.pdf",
    links=["https://github.com/qdoyen/Assignment-and-deadline-tracker"],
)
start_server(State([], DEFAULT_USERNAME, ALL_COURSES, 0))
