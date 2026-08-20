from faker import Faker
import random
import json
from pathlib import Path

fake = Faker("en_IN")

COMPANIES = [
    "TechNova Solutions",
    "CloudCore Technologies",
    "DataBridge Labs",
    "NextGen Systems",
    "FinEdge Technologies",
    "BlueWave Digital",
    "InnovateSoft",
    "CloudMatrix",
]

JOB_TITLES = [
    "Software Engineer",
    "Senior Software Engineer",
    "Frontend Developer",
    "Backend Developer",
    "Full Stack Developer",
    "Python Developer",
    "React Developer",
    "Data Analyst",
    "DevOps Engineer",
]

SKILLS = [
    "Python",
    "Java",
    "JavaScript",
    "TypeScript",
    "React",
    "Node.js",
    "FastAPI",
    "Django",
    "PostgreSQL",
    "MongoDB",
    "MySQL",
    "AWS",
    "Docker",
    "Git",
    "SQL",
]

DEGREES = [
    "BCA",
    "B.Tech",
    "B.E.",
    "MCA",
    "M.Tech",
    "MBA",
]

FIELDS = [
    "Computer Science",
    "Information Technology",
    "Data Science",
    "Software Engineering",
    "Artificial Intelligence",
]


def create_experience():
    experience = []

    for index in range(random.randint(2, 5)):
        experience.append({
            "title": random.choice(JOB_TITLES),
            "company": random.choice(COMPANIES),
            "location": fake.city(),
            "start_date": fake.date_between(
                start_date="-10y",
                end_date="-2y"
            ).isoformat(),
            "end_date": (
                None
                if index == 0
                else fake.date_between(
                    start_date="-5y",
                    end_date="-1y"
                ).isoformat()
            ),
            "description": fake.paragraph(nb_sentences=3),
        })

    return experience


def create_education():
    education = []

    for _ in range(random.randint(1, 2)):
        education.append({
            "school": fake.company() + " Institute",
            "degree": random.choice(DEGREES),
            "field_of_study": random.choice(FIELDS),
        })

    return education


def create_profile(profile_id):
    first_name = fake.first_name()
    last_name = fake.last_name()

    return {
        "id": profile_id,
        "profile_url": (
            f"http://127.0.0.1:8001/profile/{profile_id}"
        ),
        "first_name": first_name,
        "last_name": last_name,
        "full_name": f"{first_name} {last_name}",
        "headline": random.choice(JOB_TITLES),
        "about": fake.paragraph(nb_sentences=5),

        "location": {
            "city": fake.city(),
            "state": fake.state(),
            "country": "India",
        },

        "industry": random.choice([
            "Information Technology",
            "Software Development",
            "Financial Services",
            "E-commerce",
            "Education",
        ]),

        "current_position": {
            "title": random.choice(JOB_TITLES),
            "company": random.choice(COMPANIES),
            "location": fake.city(),
        },

        "experience": create_experience(),
        "education": create_education(),

        "skills": random.sample(
            SKILLS,
            random.randint(5, 10)
        ),

        "certifications": [
            {
                "name": fake.catch_phrase(),
                "issuer": random.choice(COMPANIES),
            }
            for _ in range(random.randint(0, 3))
        ],

        "languages": random.sample(
            [
                "English",
                "Hindi",
                "Marathi",
                "German",
                "French",
            ],
            random.randint(1, 3)
        ),

        "courses": [
            {
                "name": fake.catch_phrase(),
                "provider": random.choice(COMPANIES),
            }
            for _ in range(random.randint(0, 2))
        ],

        "projects": [
            {
                "name": fake.catch_phrase(),
                "description": fake.paragraph(
                    nb_sentences=2
                ),
            }
            for _ in range(random.randint(1, 3))
        ],

        "followers": random.randint(100, 500000),
        "connections": random.randint(100, 30000),
    }


def generate_profiles(count=1000):
    profiles = []

    for profile_id in range(1, count + 1):
        profiles.append(create_profile(profile_id))

    output_file = Path(__file__).parent / "profiles.json"

    with output_file.open(
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            profiles,
            file,
            indent=2,
            ensure_ascii=False
        )

    print(
        f"{count} synthetic profiles generated successfully."
    )


if __name__ == "__main__":
    generate_profiles(1000)