# El 403 del portal, medido otra vez con el OAC ya desplegado

- **Fecha:** 2026-11-28, por la noche (las horas de AWS van en UTC, donde ya es el 29)
- **Autor:** Wilson Mirano Ríos
- **Qué es:** una **medición desde fuera**, con `curl`, contra el portal publicado. No es una
  prueba de código: el 403 lo emite Lambda antes de ejecutar la función, así que no aparece en
  CloudWatch ni en ninguna prueba local.
- **Continúa** [portal_403_url_de_funcion.md](portal_403_url_de_funcion.md), que midió el 403
  cuando las URL eran públicas, y el [ADR 0032](../adr/0032-funciones-del-portal-por-cloudfront-con-oac.md),
  que propuso servirlas por CloudFront con OAC.
- **Costo:** US$ 0.00. Son peticiones HTTP; ninguna llegó a ejecutar una función.

## Punto de partida

El OAC está desplegado: `AccesoOrigenFunciones` existe en la pila (`CREATE_COMPLETE`,
2026-11-29 02:33 UTC) y las cuatro URL de función responden `AWS_IAM` a
`aws lambda get-function-url-config`. La página estática sí se sirve: `index.html` y
`tablero.html` responden **200** por CloudFront.

Las funciones seguían en 403. La medición muestra que **ya no es un 403, son dos**, con causas
distintas, y que el diseño del ADR 0032 estaba incompleto, no equivocado.

## Lo medido

Todo contra `https://d1zqoo9nh9fg5e.cloudfront.net` (salida `PortalUrl` de la pila), el
28/11/2026 por la noche.

| # | Petición | Código | Qué respondió |
|---|---|---|---|
| 1 | `GET /api/estado`, sin cuerpo | 403 | `Forbidden. Invoking a Function URL requires both the lambda:InvokeFunctionUrl and lambda:InvokeFunction permissions.` |
| 2 | `POST /api/estado`, sin cuerpo | 403 | el mismo mensaje |
| 3 | `POST /api/estado` con cuerpo `{}` | 403 | `InvalidSignatureException`: «The request signature we calculated does not match the signature you provided» |
| 4 | `POST /api/estado` con cuerpo `{}` **y** `x-amz-content-sha256: 44136fa3…aff8a` | 403 | vuelve al mensaje de los dos permisos |

La número 4 es la que separa las dos causas: al mandar el hash del cuerpo, **la firma pasa a ser
válida** y el único obstáculo que queda es el permiso.

## Las dos causas

### 1. Lambda exige los dos permisos, no uno

El mensaje es literal: `lambda:InvokeFunctionUrl` **y** `lambda:InvokeFunction`. La plantilla solo
declaraba el primero.

El 28/11 se intentó cambiar la acción del permiso existente a `lambda:InvokeFunction` y
CloudFormation rechazó la pila: `FunctionUrlAuthType is only supported for lambda:InvokeFunctionUrl
action`. La lectura correcta de ese rechazo no era «no se puede», sino **«son dos permisos»**: el
segundo va en su propio `AWS::Lambda::Permission`, sin `FunctionUrlAuthType`. Eso es lo que ahora
declara la plantilla en `PermisoInvocarPortal{Firmar,Estado,Kpis,Revision}`.

### 2. CloudFront firma la petición, pero no calcula el hash del cuerpo

Con OAC sobre una URL de función, **el cliente tiene que mandar el SHA-256 del cuerpo** en
`x-amz-content-sha256`; CloudFront lo usa como hash de la carga al firmar con SigV4. Sin esa
cabecera, un GET funciona —no tiene cuerpo— y cualquier POST con cuerpo falla con
`InvalidSignatureException`. Está en la documentación de CloudFront para orígenes de URL de
función de Lambda, y es el mismo síntoma que reportan otros en re:Post.

Por eso [`portal/app.js`](../../portal/app.js) calcula ahora el hash con `crypto.subtle.digest`
antes de cada llamada y lo manda. El portal siempre va por HTTPS, así que `crypto.subtle` está
disponible. Un GET sigue sin mandar nada.

## Cómo repetirla

```bash
U=https://d1zqoo9nh9fg5e.cloudfront.net
curl -s -o /dev/null -w "%{http_code}\n" "$U/index.html"              # 200
curl -s -X POST "$U/api/estado" -d '{}'                               # InvalidSignatureException
H=$(printf '{}' | sha256sum | cut -d' ' -f1)
curl -s -X POST "$U/api/estado" -H "x-amz-content-sha256: $H" -d '{}' # los dos permisos
```

## Estado

**El 403 sigue abierto.** Las dos correcciones están en el repositorio y probadas —`cfn-lint` sin
hallazgos, `tests/test_portal_infra.py` con 28 casos— pero **no desplegadas**. Se dará por cerrado
cuando, después del despliegue, la petición 4 devuelva 401 (la función pidiendo el token) en vez
de 403, y las cuatro tarjetas del portal carguen con una sesión real.

Lo que esta medición **sí** deja probado: la página estática se sirve bien por CloudFront, la firma
del OAC funciona en cuanto el cliente manda el hash del cuerpo, y la causa que queda es un permiso
declarado en la plantilla.
