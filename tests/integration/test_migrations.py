from alembic import command
from alembic.config import Config
from sqlalchemy import Engine


def test_migrations_match_models_and_reverse(engine: Engine, alembic_config: Config) -> None:
    command.check(alembic_config)
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
