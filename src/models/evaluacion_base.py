"""WP 0.8: expedientes, muestra ciega y métricas con evidencia independiente."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.common import config, lake_io, rutas
from src.models import base_mad
from src.signals import senales
from src.signals.contratos import leer_entradas, validar, ENTRADAS


def priorizar(alertas: pd.DataFrame, k: int = config.TOP_K) -> pd.DataFrame:
    """Orden operativo: evidencia, percentil dentro de señal, fecha e ID estable."""
    if k <= 0 or alertas.id_alerta.duplicated().any():
        raise ValueError('k debe ser positivo y las alertas deben tener IDs únicos')
    df = alertas.copy()
    df['_evidencia'] = df.grado_evidencia.map({'alto': 2, 'medio': 1, 'indicio': 0, 'nulo': 0})
    if df._evidencia.isna().any():
        raise ValueError('Grado de evidencia inválido')
    p = pd.to_numeric(df.puntaje, errors='coerce')
    if (~np.isfinite(p)).any():
        raise ValueError('Puntajes no finitos no pueden priorizarse')
    df['_percentil_senal'] = p.groupby(df.senal).rank(method='average', pct=True)
    df = df.sort_values(['_evidencia', '_percentil_senal', 'fecha', 'id_alerta'],
                        ascending=[False, False, False, True], kind='stable')
    return df.head(k).drop(columns=['_evidencia', '_percentil_senal']).reset_index(drop=True)


def muestra_ciega(alertas: pd.DataFrame, top: pd.DataFrame,
                  n_azar: int = config.MUESTRA_REVISION_ALEATORIA) -> tuple[pd.DataFrame, list[str]]:
    """Quita puntaje, grado y selección; mezcla top y control aleatorio reproducible."""
    restantes = alertas[~alertas.id_alerta.isin(top.id_alerta)]
    if n_azar < 0:
        raise ValueError('El tamaño aleatorio no puede ser negativo')
    azar = restantes.sample(n=min(n_azar, len(restantes)), random_state=config.SEMILLA)
    muestra = (pd.concat([top, azar], ignore_index=True) if len(azar) else top.copy()).sample(
        frac=1, random_state=config.SEMILLA)
    campos = ['id_alerta', 'senal', 'resolucion', 'fecha', 'unidad_id', 'rol', 'factura_id',
              'codigo_scop', 'kg', 'motivo', 'fuentes']
    ciega = muestra[campos].copy().reset_index(drop=True)
    for c in ('confirmada', 'revisor_id', 'evidencia_ref'):
        ciega[c] = None
    return ciega, azar.id_alerta.tolist()


def _identidades_del_autor(autor_modelo: str) -> set[str]:
    """El autor escrito y su hash: el portal guarda `revisor_hash`, no el nombre.

    Comparar solo contra el nombre en claro dejaba pasar al autor del modelo como
    revisor, porque un hash nunca coincide con el literal. Si no hay sal no se
    puede verificar nada, y el control falla cerrado en vez de aprobar a ciegas.
    """
    nombre = autor_modelo.strip()
    identidades = {nombre.casefold()}
    from src.portal.revision import revisor_hash  # noqa: PLC0415  (evita el ciclo de import)
    identidades.add(revisor_hash(nombre).casefold())
    return identidades


def _revisiones(revisiones: pd.DataFrame | None, autor_modelo: str, ids: set) -> pd.DataFrame:
    campos = ['id_alerta', 'confirmada', 'revisor_id', 'evidencia_ref']
    if revisiones is None:
        return pd.DataFrame(columns=campos)
    if not set(campos) <= set(revisiones):
        raise ValueError('Revisión documental incompleta')
    r = revisiones[campos].copy()
    if r.id_alerta.isna().any() or r.id_alerta.duplicated().any() or not set(r.id_alerta) <= ids:
        raise ValueError('Revisiones con IDs ausentes, repetidos o desconocidos')
    completadas = r.confirmada.notna()
    if not r.loc[completadas, 'confirmada'].isin([True, False, 1, 0]).all():
        raise ValueError('confirmada debe ser booleana, 0/1 o nula')
    terminadas = r.loc[completadas]
    if len(terminadas):
        autores = _identidades_del_autor(autor_modelo)
        if (not autor_modelo.strip() or terminadas.revisor_id.fillna('').str.strip().eq('').any()
                or terminadas.revisor_id.str.strip().str.casefold().isin(autores).any()
                or terminadas.evidencia_ref.fillna('').str.strip().eq('').any()):
            raise ValueError('Toda decisión requiere revisor distinto del autor y referencia de evidencia')
    return r.set_index('id_alerta', drop=False)


def metricas(alertas: pd.DataFrame, top: pd.DataFrame, ids_azar: list[str], periodos: pd.DataFrame,
             revisiones: pd.DataFrame | None = None, autor_modelo: str = '',
             casos: pd.DataFrame | None = None, diferencias: pd.DataFrame | None = None,
             k: int = config.TOP_K) -> dict:
    """Sin revisión/diferencias/casos, la métrica correspondiente es null, no cero."""
    if k <= 0 or alertas.id_alerta.duplicated().any() or top.id_alerta.duplicated().any():
        raise ValueError('k positivo e IDs únicos son obligatorios')
    ids = set(alertas.id_alerta)
    if not set(top.id_alerta) <= ids or not set(ids_azar) <= ids or set(ids_azar) & set(top.id_alerta):
        raise ValueError('Top/control contienen IDs desconocidos o superpuestos')
    r = _revisiones(revisiones, autor_modelo, ids)
    decisiones = r['confirmada'] if len(r) else pd.Series(dtype=object)
    etiquetas_top = decisiones.reindex(top.id_alerta)
    etiquetas_azar = decisiones.reindex(ids_azar)
    precision = float(etiquetas_top.astype(float).mean()) if len(top) == k and etiquetas_top.notna().all() else None
    tasa_base = float(etiquetas_azar.astype(float).mean()) if len(ids_azar) == config.MUESTRA_REVISION_ALEATORIA and etiquetas_azar.notna().all() else None
    if not {'anio', 'mes'} <= set(periodos):
        raise ValueError('Faltan los períodos observados')
    if not periodos.mes.between(1, 12).all():
        raise ValueError('Mes inválido en períodos')
    meses = pd.MultiIndex.from_frame(periodos[['anio', 'mes']].drop_duplicates())
    conteos = alertas.groupby(['anio', 'mes']).id_alerta.nunique()
    if not set(conteos.index) <= set(meses):
        raise ValueError('Hay alertas de meses no observados')
    conteos = conteos.reindex(meses, fill_value=0)
    recuperacion = None
    n_casos = None
    if casos is not None:
        necesarias = {'caso_id', 'id_alerta', 'confirmado_documentalmente', 'revisor_id', 'evidencia_ref'}
        if not necesarias <= set(casos) or casos.caso_id.isna().any() or casos.caso_id.duplicated().any():
            raise ValueError('Catálogo de casos conocidos inválido')
        if not casos.confirmado_documentalmente.isin([True]).all():
            raise ValueError('Los casos conocidos deben estar confirmados documentalmente')
        if len(casos) and (not autor_modelo.strip() or casos.revisor_id.fillna('').str.strip().eq('').any()
                          or casos.revisor_id.str.strip().str.casefold().isin(_identidades_del_autor(autor_modelo)).any()
                          or casos.evidencia_ref.fillna('').str.strip().eq('').any()):
            raise ValueError('Casos conocidos requieren revisión independiente y evidencia')
        n_casos = len(casos)
        recuperacion = float(casos.id_alerta.isin(ids).mean()) if n_casos else None
    cobertura = None
    total_kg = None
    if diferencias is not None:
        if not {'caso_id', 'id_alerta', 'kg_diferencia', 'evidencia_ref'} <= set(diferencias):
            raise ValueError('Falta trazabilidad de las diferencias atribuibles')
        kg = pd.to_numeric(diferencias.kg_diferencia, errors='coerce')
        if diferencias.caso_id.isna().any() or diferencias.caso_id.duplicated().any() or (~np.isfinite(kg)).any() or diferencias.evidencia_ref.fillna('').str.strip().eq('').any():
            raise ValueError('Diferencias sin clave única, kg finitos o evidencia')
        kg = kg.clip(lower=0)
        total_kg = float(kg.sum())
        cobertura = float(kg[diferencias.id_alerta.isin(ids)].sum() / total_kg) if total_kg else None
    evaluadas = decisiones.dropna()
    return {
        'precision@20_documental' if k == 20 else f'precision@{k}_documental': precision,
        'tasa_base_control_aleatorio': tasa_base,
        'recuperacion_casos_conocidos': recuperacion, 'casos_conocidos': n_casos,
        'pct_kg_cubiertos': cobertura, 'kg_diferencia_total_atribuible': total_kg,
        'alertas_total': len(alertas), 'top_disponibles': len(top),
        'top_revisadas': int(etiquetas_top.notna().sum()), 'control_disponible': len(ids_azar),
        'control_revisadas': int(etiquetas_azar.notna().sum()),
        'revisadas_total': len(evaluadas), 'confirmadas_total': int(evaluadas.astype(float).sum()),
        'alertas_por_mes': {f'{a}-{m:02d}': int(n) for (a, m), n in conteos.items()},
        'alertas_por_mes_media': float(conteos.mean()) if len(conteos) else None,
        'alertas_por_mes_max': int(conteos.max()) if len(conteos) else None,
        'nota': 'Métricas documentales requieren revisión independiente; no se usan etiquetas débiles S1/S8. Cobertura de kg requiere casos atribuibles, no volumen de operación.',
    }


def ejecutar(tablas: dict, tipo_datos: str, destino: Path, revisiones=None, autor_modelo='',
             casos=None, diferencias=None) -> dict:
    """Calcula y exporta; tablas de prueba solo fuera del repo o en .build/."""
    if tipo_datos not in {'reales', 'muestra_enmascarada', 'prueba'}:
        raise ValueError('Declare tipo_datos: reales, muestra_enmascarada o prueba')
    destino = Path(destino)
    if tipo_datos == 'prueba' and destino.resolve().is_relative_to(config.RAIZ_REPO.resolve()) and not destino.resolve().is_relative_to((config.RAIZ_REPO / '.build').resolve()):
        raise ValueError('Los resultados de prueba no se guardan como evidencias versionadas; use .build/')
    if not set(ENTRADAS) <= tablas.keys():
        raise ValueError('Faltan tablas de entrada WP 0.8')
    tablas = {t: validar(tablas[t], t) for t in ENTRADAS} | (
        {'sobrecobros': tablas['sobrecobros']} if 'sobrecobros' in tablas else {})
    alertas = senales.calcular(tablas)
    p = base_mad.puntuar(tablas['unidad_mes'].loc[tablas['unidad_mes'].anio.eq(config.ANIO_PILOTO)])
    top = priorizar(alertas)
    ciega, azar = muestra_ciega(alertas, top)
    observadas = [('compras', 'S2'), ('produccion', 'S11')]
    periodos = pd.concat([tablas['unidad_mes'].loc[tablas['unidad_mes'].anio.eq(2020), ['anio', 'mes']],
                          *[pd.DataFrame({'anio': tablas[t].loc[senales._ventana(tablas[t], s), 'fecha'].dt.year,
                                         'mes': tablas[t].loc[senales._ventana(tablas[t], s), 'fecha'].dt.month})
                            for t, s in observadas]], ignore_index=True).drop_duplicates()
    m = metricas(alertas, top, azar, periodos, revisiones, autor_modelo, casos, diferencias)
    resultado = {
        'paquete': 'WP 0.8', 'tipo_datos': tipo_datos,
        'estado': 'calculado_pendiente_validacion' if any(m[x] is None for x in (f'precision@{config.TOP_K}_documental', 'tasa_base_control_aleatorio', 'recuperacion_casos_conocidos', 'pct_kg_cubiertos')) else 'medido_con_evidencia_documental',
        'entradas': {t: len(df) for t, df in tablas.items()}, 'metricas': m,
        'modelo': {'unidad_mes': len(p), 'evaluable': int(p.z.notna().sum()),
                   'no_evaluable': int(p.z.isna().sum()), 'alertas_mad': int(p.alerta_base.sum()),
                   'variable': 'log(S/ combustible por tonelada del rol)', 'umbral_abs_z': config.UMBRAL_Z_MAD},
        'senales': senales.resumen(alertas).set_index('senal').alertas.to_dict(),
        'evaluabilidad': senales.evaluabilidad(tablas),
        'S8': 'no_resoluble', 'S12': 'WP 0.11 pendiente',
        'control_F08': 'disponible' if 'sobrecobros' in tablas else 'no_disponible',
        'metas_referencia_no_resultados': {'precision_documental': config.META_PRECISION_DOCUMENTAL,
                                          'recuperacion_casos': config.META_RECUPERACION_CASOS,
                                          'pct_kg_cubiertos': config.META_KG_CUBIERTOS,
                                          'alertas_por_mes': config.META_ALERTAS_MES},
        'priorizacion': 'Grado de evidencia, percentil de puntaje dentro de señal, fecha descendente e ID; criterio operativo, no probabilidad de robo ni puntaje calibrado entre señales.',
        'nota_tipo_datos': 'Declaración del operador; la interfaz no certifica por sí sola procedencia ni anonimización.',
    }
    # Todos los cálculos/validaciones se completan antes de reemplazar evidencias.
    texto = json.dumps(resultado, ensure_ascii=False, indent=2, allow_nan=False)
    destino.mkdir(parents=True, exist_ok=True)
    top.to_csv(destino / 'top20_base.csv', index=False)
    ciega.to_csv(destino / 'expedientes_revision.csv', index=False)
    (destino / 'linea_base_tecnica.json').write_text(texto + '\n', encoding='utf-8')
    p.to_parquet(destino / 'puntajes_unidad_mes.parquet', index=False)
    return resultado


# --- Datos reales en Gold (29/11/2026) --------------------------------------------------
# La vía de Silver de arriba lee las interfaces del WP 0.8 (silver/compras_glp, silver/unidades),
# que el lago desplegado no tiene: las señales reales las calcula el job de Gold en fact_alerta.
# Esta vía toma esas alertas y las revisiones del portal y aplica las mismas funciones
# (priorizar, muestra_ciega, metricas), así la muestra y las métricas tienen un solo origen.
CONSULTA_ALERTAS = ('SELECT id_alerta, senal, resolucion, fecha, unidad_id, rol, factura_id, codigo_scop, kg, '
                    'motivo, fuentes, puntaje, grado_evidencia, anio, mes FROM costagas_gold.fact_alerta')
CONSULTA_REVISIONES = ('SELECT id_alerta, estado, evidencia_ref, revisor_hash, revisado_en '
                       'FROM costagas_gold.revision_alerta')
# Identificador de la adjudicación automática por contraste de registros
# (sql/athena/queries/revision_por_contraste.sql): no es una persona y no cuenta como revisión
# independiente.
ADJUDICACION_POR_CONTRASTE = hashlib.sha256(b'contraste-registros-2026-11-29').hexdigest()
# Columnas de la muestra que se versiona: sin unidad_id ni rol, que identifican la placa.
CAMPOS_MUESTRA_PUBLICA = ['id_alerta', 'senal', 'resolucion', 'fecha', 'factura_id', 'codigo_scop',
                          'kg', 'motivo']


def revisiones_independientes(revision_alerta: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Revisiones del portal en el formato de `--revisiones`, sin la adjudicación automática."""
    from src.models import revisiones_csv  # noqa: PLC0415

    automatica = revision_alerta.revisor_hash.astype(str).str.casefold().eq(ADJUDICACION_POR_CONTRASTE)
    return revisiones_csv.convertir(revision_alerta.loc[~automatica]), int(automatica.sum())


def muestra_aleatoria_revisada(revisiones: pd.DataFrame, ids_top) -> dict:
    """Lo que decidió el revisor independiente fuera del top, en la lista aleatoria de v_revision_ciega.

    `sin_concluir` (confirmada nula) se cuenta aparte y no entra en la proporción.
    """
    fuera = revisiones.loc[~revisiones.id_alerta.isin(set(ids_top))]
    decididas = fuera.loc[fuera.confirmada.notna()]
    confirmadas = int(decididas.confirmada.astype(float).sum()) if len(decididas) else 0
    return {'revisadas': len(fuera), 'decididas': len(decididas), 'confirmadas': confirmadas,
            'descartadas': len(decididas) - confirmadas, 'sin_concluir': len(fuera) - len(decididas),
            'confirmadas_sobre_decididas': confirmadas / len(decididas) if len(decididas) else None,
            'origen': 'costagas_gold.v_revision_ciega: alertas pendientes en orden aleatorio por semana ISO, '
                      'sin puntaje ni grado'}


def ejecutar_gold(alertas: pd.DataFrame, revision_alerta: pd.DataFrame, sal: str, destino: Path,
                  autor_modelo: str) -> dict:
    """Línea base con las alertas de fact_alerta y las revisiones de revision_alerta.

    `autor_modelo` es el usuario del portal que entrenó el modelo: el portal guarda el hash de
    ese usuario con la sal de Parameter Store, así que el control compara contra ese hash.
    """
    from src.portal.revision import revisor_hash  # noqa: PLC0415

    if not autor_modelo.strip() or not sal:
        raise ValueError('Sin autor del modelo o sin sal no se puede verificar la independencia')
    alertas = alertas.copy()
    alertas['fecha'] = pd.to_datetime(alertas.fecha)
    alertas['anio'] = alertas.anio.astype(int)
    alertas['mes'] = alertas.mes.astype(int)
    revisiones, excluidas = revisiones_independientes(revision_alerta)
    # Un id que no está en fact_alerta no es una revisión de ninguna alerta (el portal valida el
    # formato, no la existencia): se excluye y se declara, en vez de abortar el lote entero.
    inexistentes = sorted(set(revisiones.id_alerta) - set(alertas.id_alerta))
    revisiones = revisiones.loc[~revisiones.id_alerta.isin(inexistentes)].reset_index(drop=True)
    autor = revisor_hash(autor_modelo.strip(), sal=sal).casefold()
    terminadas = revisiones.loc[revisiones.confirmada.notna()]
    if terminadas.revisor_id.str.casefold().eq(autor).any():
        raise ValueError('Toda decisión requiere revisor distinto del autor y referencia de evidencia')
    top = priorizar(alertas)
    ciega, azar = muestra_ciega(alertas, top)
    periodos = alertas[['anio', 'mes']].drop_duplicates()
    m = metricas(alertas, top, azar, periodos, revisiones, autor_modelo)
    m['muestra_aleatoria_revisada'] = muestra_aleatoria_revisada(revisiones, top.id_alerta)
    clave_p = f'precision@{config.TOP_K}_documental'
    causas = {
        clave_p: None if m[clave_p] is not None else
        f'{m["top_revisadas"]} de las {m["top_disponibles"]} alertas del top tienen decisión independiente',
        'tasa_base_control_aleatorio': None if m['tasa_base_control_aleatorio'] is not None else
        f'{m["control_revisadas"]} de las {m["control_disponible"]} alertas del control de esta muestra '
        'tienen decisión independiente',
        'recuperacion_casos_conocidos': 'sin catálogo de casos conocidos firmado por un revisor independiente',
        'pct_kg_cubiertos': 'sin diferencias atribuibles firmadas por un revisor independiente',
    }
    resultado = {
        'paquete': 'WP 0.8', 'tipo_datos': 'reales', 'fuente': 'gold',
        'estado': 'calculado_pendiente_validacion' if any(
            m[x] is None for x in (clave_p, 'tasa_base_control_aleatorio', 'recuperacion_casos_conocidos',
                                   'pct_kg_cubiertos')) else 'medido_con_evidencia_documental',
        'entradas': {'fact_alerta': len(alertas), 'revision_alerta': len(revision_alerta),
                     'revisiones_independientes': len(revisiones),
                     'adjudicacion_automatica_excluida': excluidas,
                     'ids_revisados_que_no_existen_en_fact_alerta': inexistentes},
        'metricas': m, 'causas_null': {k: v for k, v in causas.items() if v},
        'senales': {str(k): int(v) for k, v in alertas.groupby('senal').id_alerta.nunique().items()},
        'muestra_revision': {'archivo': 'expedientes_revision.csv', 'top': len(top), 'aleatorias': len(azar),
                             'semilla': config.SEMILLA,
                             'regla': 'priorizar (grado, percentil del puntaje dentro de la señal, fecha) y '
                                      'muestra_ciega; el archivo no dice cuáles son del top'},
        'autor_modelo_verificado_por_hash': True,
        'metas_referencia_no_resultados': {'precision_documental': config.META_PRECISION_DOCUMENTAL,
                                          'recuperacion_casos': config.META_RECUPERACION_CASOS,
                                          'pct_kg_cubiertos': config.META_KG_CUBIERTOS,
                                          'alertas_por_mes': config.META_ALERTAS_MES},
        'consultas': {'alertas': CONSULTA_ALERTAS, 'revisiones': CONSULTA_REVISIONES},
    }
    texto = json.dumps(resultado, ensure_ascii=False, indent=2, allow_nan=False, default=str)
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    publica = ciega[[c for c in CAMPOS_MUESTRA_PUBLICA if c in ciega.columns]].copy()
    publica['fecha'] = pd.to_datetime(publica.fecha).dt.date
    publica.to_csv(destino / 'expedientes_revision.csv', index=False)
    (destino / 'linea_base_tecnica.json').write_text(texto + '\n', encoding='utf-8')
    return resultado


def _leer_gold() -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """fact_alerta y revision_alerta por Athena, y la sal de Parameter Store (la del portal)."""
    import awswrangler as wr  # noqa: PLC0415
    import boto3  # noqa: PLC0415

    def leer(sql):
        return wr.athena.read_sql_query(sql, database='costagas_gold', workgroup=config.ATHENA_WORKGROUP,
                                        ctas_approach=False)

    sal = boto3.client('ssm', region_name=config.AWS_REGION).get_parameter(
        Name=config.SSM_SAL, WithDecryption=True)['Parameter']['Value']
    return leer(CONSULTA_ALERTAS), leer(CONSULTA_REVISIONES), sal


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--tipo-datos', required=True, choices=['reales', 'muestra_enmascarada', 'prueba'])
    ap.add_argument('--salida', type=Path)
    ap.add_argument('--revisiones', type=Path)
    ap.add_argument('--casos', type=Path)
    ap.add_argument('--diferencias', type=Path)
    ap.add_argument('--autor-modelo', default='')
    ap.add_argument('--fuente', choices=['silver', 'gold'], default='silver',
                    help='gold: fact_alerta y revision_alerta del lago desplegado, por Athena')
    a = ap.parse_args()
    if a.fuente == 'gold':
        if a.tipo_datos != 'reales':
            ap.exit(2, 'La fuente gold solo existe con datos reales\n')
        try:
            r = ejecutar_gold(*_leer_gold(), a.salida or config.RAIZ_REPO / 'docs/evidencias', a.autor_modelo)
        except ValueError as exc:
            ap.exit(2, f'WP 0.8 pendiente: {exc}\n')
        print(f'WP 0.8: {r["estado"]}; {r["entradas"]["revisiones_independientes"]} revisiones independientes')
        raise SystemExit(0)
    salida = a.salida or config.RAIZ_REPO / ('.build/wp-0.8' if a.tipo_datos == 'prueba' else 'docs/evidencias')
    try:
        tablas = leer_entradas()
        control = lake_io.leer_parquet(rutas.ruta('silver', 'control_sobrecobros'))
        if not control.empty:
            tablas['sobrecobros'] = control
        leer = lambda p: pd.read_csv(p) if p else None
        resultado = ejecutar(tablas, a.tipo_datos, salida, leer(a.revisiones), a.autor_modelo,
                              leer(a.casos), leer(a.diferencias))
    except (FileNotFoundError, ValueError) as exc:
        ap.exit(2, f'WP 0.8 pendiente: {exc}\n')
    print(f'WP 0.8: {resultado["estado"]}; expedientes y métricas en {salida}')
