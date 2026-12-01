from pathlib import Path

from ga.loader import load_data


def main():

    data_dir = Path("data/processed")

    classes, lecturers, eligibility = load_data(data_dir)

    print("Classes:", len(classes))
    print("Lecturers:", len(lecturers))
    print("Eligibility pairs:", len(eligibility))

    first_class = next(iter(classes.values()))
    print(first_class)

    first_lecturer = next(iter(lecturers.values()))
    print(first_lecturer)


if __name__ == "__main__":
    main()
