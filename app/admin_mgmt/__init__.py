"""
Step D - Admin management package.

Usage (inside your create_app(), AFTER db / login_manager are initialised):

    from app.admin_mgmt import init_admin_mgmt
    init_admin_mgmt(app)

Imports are done lazily inside the function so importing this package never
causes a circular import.
"""


def init_admin_mgmt(app):
    from . import models, people, subjects  # noqa: F401  (registers models + routes)
    from .blueprint import bp
    from .cli import seed_subjects_command

    if "admin_mgmt" not in app.blueprints:
        app.register_blueprint(bp)
    app.cli.add_command(seed_subjects_command)
    return app
