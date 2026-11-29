"""Cada prueba de integración corre sobre un lago temporal (LAKE_URI=file://<tmp>)."""
import importlib
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("SEUDONIMO_SAL", "sal-de-prueba")
# Glue 5.0 usa Spark 3.5 y PySpark trae su Spark compatible. Un SPARK_HOME global
# apuntando a Spark 4 hace que las pruebas arranquen una JVM incompatible; quitarlo
# solo del proceso de pytest no altera la configuración de Windows.
os.environ.pop("SPARK_HOME", None)
# Spark arma su URL interna con el nombre del equipo y un guion bajo la invalida
# («Invalid Spark URL: spark://HeartbeatReceiver@Laptop_Anghelo»). Sin esto, en esas
# maquinas la sesion ni siquiera arranca.
os.environ.setdefault("SPARK_LOCAL_HOSTNAME", "localhost")

# Los paquetes de Spark se resuelven al arrancar la JVM, no al crear la sesión:
# si se piden después, Iceberg queda fuera del classpath. Por eso se declaran
# aquí, antes de que CI cree la sesión. En local el acceso a Maven puede quedarse
# esperando; allí corren las pruebas Spark normales y se omiten explícitamente
# solo las pruebas que necesitan Iceberg.
_CI = os.environ.get("CI", "").strip().lower() in {"1", "true", "yes"}
if _CI and importlib.util.find_spec("pyspark") is not None:
    from src.glue.iceberg import PAQUETE

    os.environ.setdefault("PYSPARK_SUBMIT_ARGS", f"--packages {PAQUETE} pyspark-shell")


@pytest.fixture()
def lago(tmp_path, monkeypatch):
    from src.common import config

    monkeypatch.setattr(config, "LAKE_URI", f"file://{tmp_path.as_posix()}/lake")
    return tmp_path


def _sin_pyspark() -> bool:
    return importlib.util.find_spec("pyspark") is None


def _spark_no_disponible() -> str | None:
    """Motivo por el que no se puede correr Spark aquí, o None si sí se puede."""
    if _sin_pyspark():
        return "pyspark no instalado (requirements-spark.txt)"
    if os.name == "nt":
        # Sin winutils.exe, Hadoop no puede ni leer un archivo local:
        # UnsatisfiedLinkError: NativeIO$Windows.access0. La sesion llega a crearse,
        # asi que no basta con atrapar el error al crearla: hay que comprobarlo antes
        # para que el motivo de la omision sea el de verdad.
        hadoop = os.environ.get("HADOOP_HOME")
        bin_hadoop = Path(hadoop, "bin") if hadoop else None
        if not (bin_hadoop and (bin_hadoop / "winutils.exe").exists()
                and (bin_hadoop / "hadoop.dll").exists()):
            return ("Hadoop nativo incompleto en HADOOP_HOME (se requieren winutils.exe y "
                    "hadoop.dll); Spark no puede leer archivos locales en Windows")
    return None


@pytest.fixture(scope="session")
def spark(tmp_path_factory):
    """Una sola sesión para toda la suite, ya con el catálogo Iceberg.

    `spark.sql.extensions` solo se aplica al crear la sesión: si una prueba
    abriera antes una sesión sin Iceberg, `MERGE INTO` no se podría ni analizar.
    Por eso hay una sola y la crea esta fixture.

    En Windows, Spark necesita además HADOOP_HOME con winutils.exe; si no está,
    las pruebas se omiten en lugar de fallar. En Linux (CI y Glue) corren.
    """
    motivo = _spark_no_disponible()
    if motivo:
        pytest.skip(motivo)
    # El worker de Python lo lanza la JVM, y si no se le dice con que interprete,
    # usa el `python` del PATH. Cuando ese no es el del entorno virtual, el worker
    # arranca sin pyspark y el driver se queda esperando el saludo:
    # «Python worker failed to connect back» (asi fallaba test_dimensiones.py en
    # Windows). `sys.executable` es el interprete que ya tiene todo instalado.
    python_exec = sys.executable
    if os.name == "nt":
        # Spark lanza workers desde Java; la ruta del venv bajo `C:\BIG DATA` lleva
        # espacios y el launcher de Windows no siempre la tokeniza como ejecutable.
        # El alias 8.3 apunta al mismo archivo y evita ese fallo del worker.
        import ctypes  # noqa: PLC0415

        corto = ctypes.create_unicode_buffer(32768)
        if ctypes.windll.kernel32.GetShortPathNameW(python_exec, corto, len(corto)):
            python_exec = corto.value
    os.environ["PYSPARK_PYTHON"] = python_exec
    os.environ["PYSPARK_DRIVER_PYTHON"] = python_exec
    almacen = "file:///" + tmp_path_factory.mktemp("almacen").as_posix().lstrip("/")
    try:
        if _CI:
            from src.glue.gold_job import crear_sesion  # noqa: PLC0415

            s = crear_sesion(almacen, almacen=almacen, tipo="hadoop", app="tests")
        else:
            from pyspark.sql import SparkSession  # noqa: PLC0415

            s = (SparkSession.builder.master("local[2]").appName("tests")
                 .config("spark.sql.shuffle.partitions", "2")
                 .config("spark.sql.session.timeZone", "America/Lima")
                 .config("spark.driver.host", "127.0.0.1")
                 .config("spark.ui.enabled", "false")
                 .getOrCreate())
    except Exception as e:                      # noqa: BLE001
        pytest.skip(f"no se pudo iniciar Spark local: {e}")
    yield s
    s.stop()


@pytest.fixture(scope="session")
def spark_iceberg(spark):
    """La misma sesión: el catálogo `glue_catalog` apunta a una carpeta temporal."""
    if not _CI:
        pytest.skip("Iceberg necesita resolver runtime de Maven; las pruebas completas corren en CI")
    return spark
