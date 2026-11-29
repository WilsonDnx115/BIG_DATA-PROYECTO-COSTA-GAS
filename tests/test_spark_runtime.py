"""El entorno de pytest debe usar el Spark que acompaña al PySpark del proyecto."""
import os


def test_pytest_no_hereda_spark_home_global():
    assert "SPARK_HOME" not in os.environ
