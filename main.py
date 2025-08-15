"""
Programmer: Setayesh Soheili

I know that it's not the best code ever, but it's my little step into
the world of cryptography and terminal applications.
This is a simple terminal application that allows you to securely store
and manage notes using encryption.
It uses PBKDF2 for key derivation and Fernet symmetric encryption to
protect your notes.
Hope you find it useful and educational!
"""

import base64
import getpass
import json
import os
import re
import sys
import time

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

console = Console()


def type_effect(text, delay=0.002, style="green"):
    for char in text:
        console.print(char, style=style, end="")
        sys.stdout.flush()
        time.sleep(delay)
    console.print()


def show_logo():
    logo = r"""
   _____        __     _____          _ 
  / ____|      / _|   |  __ \        | |
 | (___   __ _| |_ ___| |__) |_ _  __| |
  \___ \ / _` |  _/ _ \  ___/ _` |/ _` |
  ____) | (_| | ||  __/ |  | (_| | (_| |
 |_____/ \__,_|_| \___|_|   \__,_|\__,_|
                                        
    """
    console.print(Panel(logo, style="bold green"))


def derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=390_000,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))


class Vault:
    def __init__(self, folder: str, key: bytes):
        self.folder = folder
        self.file = os.path.join(folder, "notes.dat")
        self.fernet = Fernet(key)

        if not os.path.exists(folder):
            os.makedirs(folder)
            self.data = []
            self.save()
        else:
            self.load()

    def save(self):
        encrypted = self.fernet.encrypt(json.dumps(self.data).encode())
        with open(self.file, "wb") as f:
            f.write(encrypted)

    def load(self):
        if not os.path.exists(self.file):
            self.data = []
            self.save()
            return

        with open(self.file, "rb") as f:
            encrypted = f.read()

        try:
            self.data = json.loads(self.fernet.decrypt(encrypted))
        except Exception:
            console.print("[red]❌ Wrong password or corrupted file![/red]")
            exit()

    def add(self, text: str):
        self.data.append(text)
        self.save()
        console.print("[bold green]✔ Note added successfully.[/bold green]")

    def list_notes(self):
        if not self.data:
            console.print("[yellow]No notes found[/yellow]")
            return

        table = Table(title="📝 Your Notes")
        table.add_column("ID", justify="center", style="cyan")
        table.add_column("Preview", style="green")
        table.add_column("Length", justify="right", style="magenta")

        for idx, note in enumerate(self.data, 1):
            preview = note[:50] + "..." if len(note) > 50 else note
            table.add_row(str(idx), preview, str(len(note)))

        console.print(table)

    def read(self, idx: int):
        if 0 <= idx < len(self.data):
            console.print(
                Panel(self.data[idx], title=f"Note {idx + 1}", style="bold green")
            )
        else:
            console.print("[red]Invalid ID[/red]")

    def delete(self, idx: int):
        if 0 <= idx < len(self.data):
            self.data.pop(idx)
            self.save()
            console.print("[yellow]Deleted successfully[/yellow]")
        else:
            console.print("[red]Invalid ID[/red]")

    def edit(self, idx: int, new_text: str):
        if 0 <= idx < len(self.data):
            self.data[idx] = new_text
            self.save()
            console.print("[green]Updated successfully[/green]")
        else:
            console.print("[red]Invalid ID[/red]")

    def search(self, keyword: str):
        results = [(i, n) for i, n in enumerate(self.data) if keyword.lower() in n.lower()]

        if not results:
            console.print(f"[yellow]No matches found for '{keyword}'[/yellow]")
            return

        table = Table(title=f"🔍 Search results for '{keyword}'")
        table.add_column("ID", style="cyan")
        table.add_column("Preview", style="green")

        for idx, note in results:
            preview_text = note[:100] + ("..." if len(note) > 100 else "")
            preview = re.sub(
                f"({keyword})", r"[bold red]\1[/bold red]", preview_text, flags=re.IGNORECASE
            )
            table.add_row(str(idx + 1), preview)

        console.print(table)


def main():
    os.system("cls" if os.name == "nt" else "clear")
    show_logo()
    type_effect(
        "Welcome to [SafePad] - Your encrypted hacker vault 🔒",
        style="bold green",
        delay=0.003,
    )

    password = getpass.getpass("Enter your encryption key: ")
    folder = os.path.join(os.path.expanduser("~"), ".cryptonotes")
    salt_file = os.path.join(folder, "salt.bin")

    if not os.path.exists(folder):
        os.makedirs(folder)

    if not os.path.exists(salt_file):
        salt = os.urandom(16)
        with open(salt_file, "wb") as f:
            f.write(salt)
    else:
        with open(salt_file, "rb") as f:
            salt = f.read()

    key = derive_key(password, salt)
    vault = Vault(folder, key)

    menu_text = """[bold cyan]
Commands:
new     - Add a new note
list    - List all notes
read    - Read a note by ID (read 1)
del     - Delete a note by ID (del 1)
edit    - Edit a note by ID (edit 1)
search  - Search notes by keyword (search secret)
exit    - Exit the vault
[/bold cyan]"""

    while True:
        console.print(Panel(menu_text, title="💻 CryptoNotes Menu", style="magenta"))
        cmd = Prompt.ask("[bold magenta]Command[/bold magenta]").strip().lower()

        if cmd == "new":
            text = Prompt.ask("Enter your note")
            vault.add(text)
        elif cmd == "list":
            vault.list_notes()
        elif cmd.startswith("read"):
            try:
                idx = int(cmd.split()[1]) - 1
                vault.read(idx)
            except Exception:
                console.print("[red]Usage: read <ID>[/red]")
        elif cmd.startswith("del"):
            try:
                idx = int(cmd.split()[1]) - 1
                vault.delete(idx)
            except Exception:
                console.print("[red]Usage: del <ID>[/red]")
        elif cmd.startswith("edit"):
            try:
                idx = int(cmd.split()[1]) - 1
                new_text = Prompt.ask("New text")
                vault.edit(idx, new_text)
            except Exception:
                console.print("[red]Usage: edit <ID>[/red]")
        elif cmd.startswith("search"):
            try:
                keyword = cmd.split(maxsplit=1)[1]
                vault.search(keyword)
            except Exception:
                console.print("[red]Usage: search <keyword>[/red]")
        elif cmd == "exit":
            type_effect("Exiting... Stay secure! 🔒", style="bold yellow")
            break
        else:
            console.print("[red]Unknown command[/red]")


if __name__ == "__main__":
    main()
