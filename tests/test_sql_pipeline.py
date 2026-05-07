from text2sql_system.dataset.case_builder import CaseBuilder
from text2sql_system.metadata.loader import load_metrics, load_schema
from text2sql_system.nl_generation.question_generator import QuestionGenerator
from text2sql_system.sql_generation.generator import SqlGenerator
from text2sql_system.sql_generation.validator import SqlValidator
from text2sql_system.tasks import default_tasks


def test_default_tasks_generate_valid_cases():
    schema = load_schema("config/schema.json")
    metrics = load_metrics("config/metrics.json")
    builder = CaseBuilder(SqlGenerator(schema), SqlValidator(schema), QuestionGenerator())

    result = builder.build(default_tasks(metrics))

    assert result.rejected == ()
    assert len(result.cases) >= 10
    assert all(case["validated"] for case in result.cases)


def test_validator_rejects_unknown_column():
    schema = load_schema("config/schema.json")
    validator = SqlValidator(schema)

    result = validator.validate("SELECT SUM(orders.missing_amount) FROM orders;")

    assert not result.valid
    assert "Unknown column: orders.missing_amount" in result.errors
