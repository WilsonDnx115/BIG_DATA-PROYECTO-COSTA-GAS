# El portal publicado, medido desde fuera

- **Fecha:** 2026-11-30
- **Responsable:** Oftcher Anghelo Alcántara Pérez (Calidad y documentación)
- **Procedencia:** peticiones con `curl` contra la distribución de CloudFront, desde fuera de AWS
  y **sin ninguna credencial**. No se inició sesión ni se subió ningún archivo.
- **Aporta a B20.** Cubre la parte que no necesita una sesión de Cognito; lo que sí la necesita
  queda listado al final, para quien tenga un usuario del portal.
- **Costo:** US$ 0.00. Ninguna petición llegó a ejecutar una función.

## La página responde entera

| Archivo | Código |
|---|---|
| `index.html` | 200 |
| `app.js` | 200 |
| `panel.js` | 200 |
| `tablero.html` | 200 |
| `estilos.css` | 200 |
| `config.js` | 200 |

`panel.js` respondía **403** el 28/11 y hoy responde 200: el despliegue del portal se completó.

## Las cuatro funciones: el 403 y el 401 no son lo mismo

Aquí está el hallazgo, y conviene que no se pierda porque es el que confunde al depurar.

**Un POST normal a cualquiera de las cuatro funciones devuelve 403**, no 401:

```powershell
curl -s -X POST https://d1zqoo9nh9fg5e.cloudfront.net/api/estado -H "Content-Type: application/json" --data '{}'
```

> `{"message":"The request signature we calculated does not match the signature you provided..."}`

**La misma petición con el hash del cuerpo devuelve 401**, que es el estado que W22 define como
cerrado:

```powershell
curl -s -X POST https://d1zqoo9nh9fg5e.cloudfront.net/api/estado -H "Content-Type: application/json" -H "x-amz-content-sha256: 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a" --data '{}'
```

> `{"error": "falta la cabecera x-costagas-token o Authorization: Bearer"}`

Ese hash es el SHA-256 del cuerpo `{}`. La diferencia la explica el
[ADR 0032](../adr/0032-funciones-del-portal-por-cloudfront-con-oac.md): CloudFront firma la
petición con OAC pero **no calcula el hash del cuerpo**, lo manda el cliente. Sin esa cabecera la
firma no cuadra y se corta antes de llegar a la función; con ella, la función contesta y pide el
token.

**Las cuatro se comportan igual**: `firmar`, `estado`, `kpis` y `revision` devuelven 403 sin el
hash y 401 con él.

Así que el resultado de esta medición es: **W22 está cerrado**. La función responde, valida y
rechaza sin token, que es lo que había que comprobar. Un 403 en una prueba futura no significa que
se haya roto el despliegue: lo más probable es que el cliente no esté mandando el hash.

## El portal sí manda esa cabecera

`Portal.llamar()` de `app.js` calcula el SHA-256 del cuerpo y lo agrega como
`x-amz-content-sha256` antes de cada `fetch`. Todas las llamadas de `panel.js` pasan por ahí, así
que la subida, el estado y los KPI no caen en el 403.

La única petición de `panel.js` que **no** debe llevar esa cabecera es el `PUT` del archivo a la
URL prefirmada de S3: esa no va por CloudFront y lleva su propia firma, con
`x-amz-server-side-encryption: AES256`. `tests/test_portal_pagina.py` lo fija.

## Lo que falta para cerrar B20, y necesita una sesión

Esto no se puede medir sin un usuario de Cognito, y no se inventa:

1. Iniciar sesión y que la cabecera de la página muestre el usuario.
2. Subir un archivo y ver la barra de progreso llegar a 100 %.
3. Que el estado por capa se repinte solo a los 10 segundos y muestre el archivo nuevo en Bronze.
4. Que el resumen de KPI cargue, y que el KPI 3 aparezca **sin dato** en vez de con un cero
   ([ADR 0033](../adr/0033-cobertura-de-atribucion-no-bloquea.md)).
5. Que el formulario de revisión inserte en `revision_alerta` con el `revisor_hash` del token.

Una captura por paso, como pide B20. Los pasos 2 y 3 dejan rastro en el lago, así que conviene
hacerlos con un archivo de prueba acordado y avisando, para no mezclarlo con la entrega real.
