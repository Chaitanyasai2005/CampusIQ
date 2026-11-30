"""`flask seed-subjects` - idempotent; creates the five default subjects if missing."""
import click
from flask.cli import with_appcontext


@click.command("seed-subjects")
@with_appcontext
def seed_subjects_command():
    from .services import seed_default_subjects
    created = seed_default_subjects()
    click.echo(f"Default subjects ready ({created} created, others already existed).")
