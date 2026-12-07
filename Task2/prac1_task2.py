"""
DAT 5001 - Big Data Management Systems
PRAC1 Task 2
SQLite application: Cricketer database
"""

import sys
import sqlite3
import questionary

DATABASE_NAME = "cricketerdatabase.db"


def validate_country(country):
    """
    check whether entered country is a valid country in the database 
    """

    with get_database_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT country_id
        FROM countries
        WHERE country_name = ?
        """, (country,))
        country_id = cursor.fetchone()

        if country_id is not None:
            country_id = country_id[0]
        else:
            # if user enetered an invalid country, give a list
            cursor.execute("SELECT country_name FROM countries")
            countries = [row[0] for row in cursor.fetchall()]
            country = questionary.select("Please select a valid country:", choices=countries).ask()

            country_id = validate_country(country)

        return country_id


def validate_integer(value):
    """
    check whether entered value is a valid integer
    """
    try:
        number = int(value)
        return number
    except ValueError:
        new_value = questionary.text("Please enter a valid number:").ask()
        return validate_integer(new_value)


def validate_float(value):
    """
    check whether entered value is a valid float number
    """
    try:
        number = float(value)
        return number
    except ValueError:
        new_value = questionary.text("Please enter a valid number:").ask()
        return validate_float(new_value)


def insert_cricketer():
    """
    add a new record into the database
    """
    name = questionary.text("Enter cricketer name:").ask()

    # ensure valid country is entered
    country = questionary.text("Enter country:").ask()
    # if country is not valid, then validate_country will give a list of valid countries
    country_id = validate_country(country)

    matches = questionary.text("Enter number of matches played:").ask()
    matches = validate_integer(matches)
    runs = questionary.text("Enter number of runs scored:").ask()
    runs = validate_integer(runs)
    maximum = questionary.text("Enter highest score:").ask()
    maximum = validate_integer(maximum)
    average = questionary.text("Enter batting average:").ask()
    average = validate_float(average)

    # check details are correct
    confirmation = questionary.confirm("Are these details correct?").ask()
    if not confirmation:
        decision = questionary.confirm("Do you want to re-enter the details?").ask()
        if not decision:
            return 0
        else:
            insert_cricketer()

    else:
        # insert cricketer to database
        with get_database_connection() as conn:
            cursor = conn.cursor()

            # update cricketers table
            cursor.execute("""
            INSERT INTO cricketers
            (cricketer_name, country_id, matches_played, runs_scored, highest_score, batting_average)
            VALUES (?, ?, ?, ?, ?, ?)
            """, (name, country_id, matches, runs, maximum, average))

    # ask if user wants to add another cricketer
    add_another = questionary.confirm("Would you like to add another cricketer?").ask()
    if add_another:
        insert_cricketer()
    else:
        show_main_menu()

    return 0


def view_cricketers(name):
    """
    view entire database of cricketers
    """

    with get_database_connection() as conn:
        cursor = conn.cursor()

        # fetch cricketer details based on name
        # if function is called with "*" as name, all cricketers will be displayed
        cursor.execute("""
        SELECT cr.cricketer_name, co.country_name, cr.matches_played, cr.runs_scored, cr.highest_score, cr.batting_average
        FROM cricketers cr
        JOIN countries co ON cr.country_id = co.country_id
        WHERE cr.cricketer_name = ?
        """, (name,))

        output = cursor.fetchall()
        for row in output:
            print(row)

        # return to main menu once user is ready
        main_menu_return = questionary.confirm("Press enter to return to the main menu").ask()
        if main_menu_return:
            show_main_menu()

    return 0


def find_cricketer_by_name():
    """
    search for records of specific cricketer
    """

    # ask user for the name of a cricketer
    name = questionary.text("Enter cricketer name to search").ask()
    # show cricketer details based on the entered name
    view_cricketers(name)

    return 0


def find_best_score():
    """
    show cricketer with the best score in database
    """

    with get_database_connection() as conn:
        cursor = conn.cursor()

        # find maximum score (more than one cricketer may have the same highest score)
        cursor.execute("""
        SELECT MAX(highest_score)
        FROM cricketers
        """)
        max_score = cursor.fetchone()[0]

        if max_score is not None:
            cursor.execute("""
            SELECT cr.cricketer_name, co.country_name
            FROM cricketers cr
            JOIN countries co ON cr.country_id = co.country_id
            WHERE cr.highest_score = ?
            """, (max_score,))
            output = cursor.fetchall()
            for row in output:
                print(row)
        else:
            print("No cricketers found in the database")

    return 0


def update_cricketer():
    """
    amend record in database for cricketer
    """

    # ask which cricketer the user wishes to update
    name = questionary.text("Enter name of cricketer to update").ask()

    with get_database_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT cr.cricketer_id, co.country_name
        FROM cricketers cr
        JOIN countries co ON cr.country_id = co.country_id
        WHERE cr.cricketer_name = ?
        """, (name,))
        output = cursor.fetchall()

        # check that only one cricketer matches the name
        cricketer_id = None
        # if no cricketer exists, prompt user to try again
        if len(output) == 0:
            print("No cricketers found with that name")
            try_again = questionary.confirm("Do you want to try again?").ask()
            if try_again:
                update_cricketer()
            else:
                show_main_menu()
        # if more than one cricketer exists with the same name, ask user to choose the correct one
        if len(output) > 1:
            print("Multiple cricketers found with same name")
            chosen_cricketer = questionary.select(
                "Please choose the correct cricketer",
                choices = [f"{row[0]} - {row[1]}" for row in output]
            ).ask()
            cricketer_id = int(chosen_cricketer.split(" - ")[0])
        # if only one cricketer exists with the given name, use that cricketer_id
        if len(output) == 1:
            cricketer_id = output[0][0]

        # ask user to choose field to update
        chosen_field = questionary.select(
            "Please choose the field to update",
            choices = [
                "cricketer_name",
                "country_name",
                "matches_played",
                "runs_scored",
                "highest_score",
                "batting_average"
            ]
        ).ask()

        # ask user to enter a new value for their chosen field
        new_value = questionary.text(f"Enter new value for {chosen_field}").ask()

        # update the chosen field for the selected cricketer
        with get_database_connection() as conn:
            cursor = conn.cursor()
            if chosen_field == "country_name":
                # validate country name and get country_id
                country_id = validate_country(new_value)
                cursor.execute("""
                UPDATE cricketers
                SET country_id = ?
                WHERE cricketer_id = ?
                """, (country_id, cricketer_id))
            elif chosen_field == "cricketer_name":
                # no validation checks for cricketer_name
                cursor.execute("""
                UPDATE cricketers
                SET cricketer_name = ?
                WHERE cricketer_id = ?
                """, (new_value, cricketer_id))
            elif chosen_field == "batting_average":
                # validate batting_average as float
                new_value = validate_float(new_value)
                cursor.execute("""
                UPDATE cricketers
                SET batting_average = ?
                WHERE cricketer_id = ?
                """, (new_value, cricketer_id))
            else:
                # validate other fields as integer
                valid_number = validate_integer(new_value)
                cursor.execute(f"""
                UPDATE cricketers
                SET {chosen_field} = ?
                WHERE cricketer_id = ?
                """, (valid_number, cricketer_id))

            conn.commit()

    return 0


def delete_cricketer():
    """
    remove ricketer from database
    """

    # ask user to choose a cricketer to delete
    cricketer_name = questionary.text("Enter the name of the cricketer to delete").ask()

    # get cricketer_id for the given cricketer_name
    with get_database_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT cricketer_id
        FROM cricketers
        WHERE cricketer_name = ?
        """, (cricketer_name,))
        output = cursor.fetchall()

        # check that only one cricketer matches the name
        cricketer_id = None
        # if no cricketer exists, prompt user to try again
        if len(output) == 0:
            print("No cricketers found with that name")
            try_again = questionary.confirm("Do you want to try again?").ask()
            if try_again:
                delete_cricketer()
            else:
                show_main_menu()
        # if more than one cricketer exists with the same name, ask user to choose the correct one
        if len(output) > 1:
            print("Multiple cricketers found with same name")
            chosen_cricketer = questionary.select(
                "Please choose the correct cricketer",
                choices = [f"{row[0]} - {row[1]}" for row in output]
            ).ask()
            cricketer_id = int(chosen_cricketer.split(" - ")[0])
        # if only one cricketer exists with the given name, use that cricketer_id
        if len(output) == 1:
            cricketer_id = output[0][0]

        # final check to ensure deletion is desired
        print("Full cricketer details")
        cursor.execute("""
        SELECT *
        FROM cricketers
        WHERE cricketer_id = ?
        """, (cricketer_id,))
        cricketer_details = cursor.fetchone()
        print(cricketer_details)

        confirm_del = questionary.confirm("Are you sure you want to delete this cricketer?").ask()
        if confirm_del:
            cursor.execute("""
            DELETE FROM cricketers
            WHERE cricketer_id = ?
            """, (cricketer_id,))
            conn.commit()
            print("Cricketer deleted successfully")
            show_main_menu()
        else:
            print("Deletion cancelled")
            show_main_menu()

    return 0


def show_main_menu():
    """
    display the home page for the app
    """
    print("International Cricket Database")
    choice = questionary.select(
        "Please choose an option",
        choices = [
            "1. Insert Cricketer",
            "2. View All Cricketers",
            "3. Find Cricketer by Name",
            "4. Find Best Score",
            "5. Update Cricketer",
            "6. Delete Cricketer",
            "7. Exit"
        ]
    ).ask()

    match choice:
        case "Insert Cricketer":
            insert_cricketer()
        case "View All Cricketers":
            view_cricketers("*")
        case "Find Cricketer by Name":
            find_cricketer_by_name()
        case "Find Best Score":
            find_best_score()
        case "Update Cricketer":
            update_cricketer()
        case "Delete Cricketer":
            delete_cricketer()
        case "Exit":
            return 0


def get_database_connection():
    """
    establish connection to database
    """
    conn = sqlite3.connect(DATABASE_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def main():
    """
    main entry point
    """
    # create or open database
    conn = sqlite3.connect(DATABASE_NAME)

    # create tables
    with get_database_connection() as conn:
        cursor = conn.cursor()

        # create a table for countries
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS countries (
            country_id INTEGER PRIMARY KEY,
            country_name TEXT NOT NULL UNIQUE
        )
        """)

        # create a table for cricketers
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS cricketers (
            cricketer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            cricketer_name TEXT NOT NULL,
            country_id INTEGER NOT NULL,
            matches_played INTEGER NOT NULL,
            runs_scored INTEGER NOT NULL,
            highest_score INTEGER NOT NULL,
            batting_average INTEGER NOT NULL,

            FOREIGN KEY (country_id)
                REFERENCES countries(country_id)
        )
        """)

        # create list of valid countries, and their codes
        valid_countries = [
            (1, "Afghanistan"),
            (2, "Australia"),
            (3, "Bangladesh"),
            (4, "England"),
            (5, "India"),
            (6, "Ireland"),
            (7, "New Zealand"),
            (8, "Pakistan"),
            (9, "South Africa"),
            (10, "Sri Lanka"),
            (11, "West Indies"),
            (12, "Zimbabwe")
        ]

        # insert countries into database if they don't already exist
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()

            cursor.executemany("""
            INSERT OR IGNORE INTO countries
            (country_id, country_name)
            VALUES (?, ?)
            """, valid_countries)

    # start app
    show_main_menu()
    return 0


if __name__ == "__main__":
    sys.exit(main())
