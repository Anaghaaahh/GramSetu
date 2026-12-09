# seed_data.py: fills the database with SIMULATED demo data.
# Warning: this clears all existing people, visits and reminders first.
import random
from datetime import date, timedelta

import db

random.seed(42)

VILLAGES = ["Wadgaon", "Shirur", "Kanhe", "Pimpalgaon"]
NAMES = ["Sita", "Ramesh", "Anita", "Suresh", "Lata", "Mahesh",
         "Kavita", "Ganesh", "Sunita", "Vijay", "Meena", "Prakash"]
POOL = [["fever"], ["cough"], ["headache"], ["body ache", "fever"],
        ["vomiting", "diarrhea"], ["stomach pain"], ["weakness"],
        ["sore throat", "cough"], ["rash", "fever"]]


def clear_all(conn):
    conn.executescript("DELETE FROM reminders; DELETE FROM visits; DELETE FROM people;")


def add_visit(conn, person_id, visit_date, symptoms):
    temp = round(random.uniform(38.0, 39.5), 1) if "fever" in symptoms else None
    level = "visit_clinic" if ("fever" in symptoms and random.random() < 0.5) else "home_care"
    conn.execute(
        """INSERT INTO visits (person_id, visit_date, symptoms, days, temp_c,
           systolic, diastolic, level, advice) VALUES (?,?,?,?,?,?,?,?,?)""",
        (person_id, visit_date.isoformat(), ", ".join(symptoms),
         random.randint(1, 5), temp, None, None, level, "simulated"),
    )
    if level == "visit_clinic":
        due = date.today() + timedelta(days=random.randint(0, 6))
        conn.execute(
            "INSERT INTO reminders (person_id, due_date, reason) VALUES (?,?,?)",
            (person_id, due.isoformat(), "Recheck: " + ", ".join(symptoms)),
        )


def main():
    db.init_db()
    today = date.today()
    with db.get_conn() as conn:
        clear_all(conn)

        # 12 simulated people per village
        people = {}
        for v in VILLAGES:
            ids = []
            for n in NAMES:
                cur = conn.execute(
                    "INSERT INTO people (name, age, village, language) VALUES (?,?,?,?)",
                    (n, random.randint(5, 75), v, "Marathi"),
                )
                ids.append(cur.lastrowid)
            people[v] = ids

        # Baseline: about 60 visits spread over days 4 to 14 ago
        for _ in range(60):
            v = random.choice(VILLAGES)
            d = today - timedelta(days=random.randint(4, 14))
            add_visit(conn, random.choice(people[v]), d, random.choice(POOL))

        # Quiet recent days elsewhere: 1 or 2 fever cases per village
        for v in VILLAGES:
            if v == "Wadgaon":
                continue
            for _ in range(random.randint(1, 2)):
                d = today - timedelta(days=random.randint(0, 2))
                add_visit(conn, random.choice(people[v]), d, ["fever"])

        # Simulated outbreak: 8 fever cases in Wadgaon over the last 3 days
        for _ in range(8):
            d = today - timedelta(days=random.randint(0, 2))
            add_visit(conn, random.choice(people["Wadgaon"]), d, ["fever"])
    print("Simulated data created.")


if __name__ == "__main__":
    main()