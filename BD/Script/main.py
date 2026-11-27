from create_db import create_db
from import_json import import_all_json


def main():
    create_db()
    import_all_json()


if __name__ == "__main__":
    main()