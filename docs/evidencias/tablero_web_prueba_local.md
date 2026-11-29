# Tablero web · prueba local con respuestas simuladas

- **Fecha:** 2026-11-28
- **Autor:** Wilson Mirano Ríos
- **Qué es esto:** una **prueba local**, no una corrida AWS ni una validación documental.

## Qué se probó

`portal/tablero.html` y `portal/tablero.js` servidos desde `http://127.0.0.1` con un doble de
`app.js` que reemplaza `window.Portal.llamar` y devuelve filas inventadas con la forma exacta
que entrega `src/portal/kpis.py` (`{indicador, estado, filas}`). El doble vive fuera del
repositorio: no se versiona y **sus cifras no son resultados del negocio**, por eso aquí no se
copia ninguna.

## Qué se comprobó

| Comprobación | Resultado |
|---|---|
| Los nueve paneles se dibujan sin error en la consola del navegador | sí |
| Cada panel pide su vista por nombre; el navegador no manda SQL | sí |
| Los filtros de año, mes y rol recortan paneles y bandeja sin otra consulta | sí |
| Las listas de filtro se arman con los valores que traen los datos | sí |
| Una columna vacía se muestra como «sin dato», no como cero | sí |
| Una vista no desplegada se muestra como «la vista no está desplegada todavía» | sí |
| El semáforo usa rojo, ámbar y verde, no el color de la posición | sí |
| La bandeja no muestra `revisor_hash`, `nota` ni `revisado_en` | sí |
| Los ejes se rotulan; las barras arrancan en cero y las líneas no | sí |

## Qué **no** acredita

- **No prueba Athena.** Las respuestas eran simuladas; ninguna consulta llegó a AWS, así que
  esta prueba no dice nada sobre tiempos, bytes escaneados ni costo.
- **No prueba el 403 del portal.** Eso depende del cambio a CloudFront con OAC
  ([ADR 0032](../adr/0032-funciones-del-portal-por-cloudfront-con-oac.md)) y solo se puede dar
  por corregido midiéndolo después de desplegar.
- **No reemplaza las capturas del tablero** que pide el informe (B21): esas tienen que salir de
  una corrida con datos reales.

## Cómo repetirla

Las comprobaciones automáticas están en
[`tests/test_portal_tablero.py`](../../tests/test_portal_tablero.py) y
[`tests/test_portal_infra.py`](../../tests/test_portal_infra.py):

```
python -m pytest tests/test_portal_tablero.py tests/test_portal_infra.py -q
```

La prueba visual se repite sirviendo `portal/` con cualquier servidor estático y un `config.js`
válido, ya con sesión de Cognito.
