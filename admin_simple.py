# create_admin_simple.py
"""Create a FloodGuard admin. Password is visible — demo/setup use only."""

import argparse

from auth import hash_password
from db_update import create_user, get_user_by_username, initialise_database


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", required=True)
    parser.add_argument("--full-name", required=True)
    args = parser.parse_args()

    initialise_database()

    if get_user_by_username(args.username):
        print(f"User {args.username!r} already exists. Nothing changed.")
        return

    password = input("Password (visible, min 8 characters): ").strip()
    if len(password) < 8:
        print("Password too short. Nothing changed.")
        return

    create_user(
        args.username, hash_password(password), args.full_name, role="admin"
    )
    print(f"Admin {args.username!r} created. Log in with those credentials.")


if __name__ == "__main__":
    main()