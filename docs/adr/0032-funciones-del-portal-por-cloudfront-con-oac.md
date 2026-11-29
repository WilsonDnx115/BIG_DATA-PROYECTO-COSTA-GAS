# 0032 · Las funciones del portal se sirven por CloudFront con OAC

- **Fecha:** 2026-11-28
- **Estado:** aceptada
- **Responsable:** Wilson Mirano Ríos

## Contexto

Las cuatro funciones del portal (`firmar`, `estado`, `kpis`, `revision`) se publicaban con una
URL de función propia, `AuthType: NONE` y CORS hacia el dominio de CloudFront; la autorización
era el token de Cognito, que cada función verifica ([ADR 0025](0025-jwt-verificado-sin-capa-de-criptografia.md)).

Con ese diseño el portal desplegado devuelve **403 en las cuatro tarjetas**. El 403 lo emite
Lambda antes de ejecutar la función: no aparece en CloudWatch ni en ninguna prueba de código,
solo desde fuera. La medición con `curl` está en
[portal_403_url_de_funcion.md](../evidencias/portal_403_url_de_funcion.md): descarta token y
CORS, y deja la política de recurso —correcta según la documentación— como la única sospechosa.
Un intento de corregirla con `lambda:InvokeFunction` fue rechazado por CloudFormation
(`FunctionUrlAuthType is only supported for lambda:InvokeFunctionUrl action`) y se revirtió.

Hace falta una opción que no dependa de averiguar qué control de la cuenta u organización
rechaza la invocación anónima, porque esa respuesta solo la tiene el titular.

## Alternativas evaluadas

1. **Seguir con URL de función públicas** y esperar a que el titular revise el control que
   provoca el 403 en la consola.
2. **API Gateway (HTTP API)** delante de las funciones, con autorizador de Cognito.
3. **CloudFront con Origin Access Control de tipo `lambda`**: las URL pasan a
   `AuthType: AWS_IAM` y CloudFront firma cada petición al origen con SigV4.

## Criterio

Se elige la 3.

- **No depende del titular.** Con `AWS_IAM` no hay invocación anónima que validar: el 403 por
  política abierta desaparece porque ya no hay política abierta.
- **Costo.** CloudFront ya existe en el stack para servir el portal; los cuatro orígenes y sus
  cuatro comportamientos no agregan recurso facturable. API Gateway sí es un servicio más, con
  su propio precio por millón de peticiones, y el tope del proyecto es US$ 1.
- **Superficie.** Las URL de función dejan de ser alcanzables desde internet y dejan de
  aparecer en el navegador: `config.js` pasa a emitir rutas relativas `/api/<función>`.
- **CORS.** Portal y funciones quedan en el mismo origen, así que el bloque `Cors` se elimina:
  no hay petición cruzada que permitir.
- Se descarta la 1 porque bloquea el paquete entero esperando una respuesta que no está en
  nuestras manos, y la 2 por el servicio y el gasto adicionales.

## Consecuencia

- [`infra/cloudformation/stack.yaml`](../../infra/cloudformation/stack.yaml):
  - `AccesoOrigenFunciones`, un `AWS::CloudFront::OriginAccessControl` con
    `OriginAccessControlOriginType: lambda`, `SigningBehavior: always`, `SigningProtocol: sigv4`.
  - Cuatro orígenes `fn-firmar|estado|kpis|revision`, cuyo `DomainName` sale del host de la URL
    de función, y cuatro `CacheBehaviors` con `PathPattern: /api/<función>*`, las políticas
    administradas *CachingDisabled* y *AllViewerExceptHostHeader* —el origen firmado necesita
    su propio `Host`, no el del visitante.
  - Las cuatro `AWS::Lambda::Url` pasan a `AuthType: AWS_IAM` y pierden `Cors`.
  - Los cuatro `AWS::Lambda::Permission` pasan a `Principal: cloudfront.amazonaws.com`,
    `FunctionUrlAuthType: AWS_IAM` y `SourceArn` de la distribución: solo esta distribución
    invoca estas funciones.
  - La variable `PORTAL_ORIGEN` se elimina de las cuatro funciones. Ya no hace falta —mismo
    origen— y además creaba una dependencia circular función → distribución → URL → función.
- **El token viaja en su propia cabecera.** CloudFront reescribe `Authorization` con su firma
  SigV4 al llamar al origen, así que el token de Cognito no sobrevive a ese salto.
  [`src/portal/__init__.py`](../../src/portal/__init__.py) acepta `x-costagas-token` y mantiene
  `Authorization: Bearer` para quien llame a la función directamente, como las pruebas;
  [`portal/app.js`](../../portal/app.js) manda las dos.
- [`infra/scripts/deploy.sh`](../../infra/scripts/deploy.sh) genera `config.js` con
  `/api/firmar`, `/api/estado`, `/api/kpis` y `/api/revision`.
- Lo comprueba [`tests/test_portal_infra.py`](../../tests/test_portal_infra.py).

**Lo que esto no acredita.** El diseño está en la plantilla y `cfn-lint` no reporta hallazgos,
pero el 403 solo se puede dar por corregido con una medición desde el navegador o con `curl`
después de desplegar. Mientras no exista esa evidencia, el defecto sigue abierto.
