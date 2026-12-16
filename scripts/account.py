"""Create or rotate one local account. Prompts keep passwords out of command history."""

import argparse
from getpass import getpass
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from backend.access import ROLES, hash_password


def main():
    parser = argparse.ArgumentParser(description="إعداد حساب محلي")
    parser.add_argument("file", type=Path)
    parser.add_argument("username")
    parser.add_argument("role", choices=sorted(ROLES))
    args = parser.parse_args()
    if not re.fullmatch(r"[\w.-]{2,80}", args.username, re.UNICODE):
        parser.error("اسم المستخدم يقبل الحروف والأرقام والنقاط والشرطات.")
    password = getpass("كلمة المرور: ")
    if not 12 <= len(password) <= 256 or password != getpass("أعد كتابة كلمة المرور: "):
        parser.error("يلزم تطابق كلمتي المرور وطول مناسب.")
    accounts = json.loads(args.file.read_text(encoding="utf-8")) if args.file.exists() else {}
    accounts[args.username] = {"role": args.role, "password_hash": hash_password(password)}
    args.file.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=args.file.parent, delete=False) as handle:
        tmp = Path(handle.name)
        json.dump(accounts, handle, ensure_ascii=False, indent=2)
    tmp.replace(args.file)
    print("اتحفظ الحساب.")


if __name__ == "__main__":
    main()
