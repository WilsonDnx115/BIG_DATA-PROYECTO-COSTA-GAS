# El portal publicado responde 403 en sus cuatro tarjetas

- **Fecha:** 2026-11-28
- **Responsable:** Wilson Mirano Ríos (Ingeniería de datos)
- **Procedencia:** la página publicada en CloudFront, abierta en un navegador; `curl` contra las
  URL de función; `aws lambda get-policy` y `aws cloudformation describe-stack-events`, todo con
  el perfil `costagas`. **Ninguna corrida de Glue ni consulta de Athena**: costo US$ 0.00.
- **Cierra la parte medible de** B20, las pruebas del portal publicado.

## Lo que se midió

El portal carga y el inicio de sesión funciona: se creó el usuario `wilson` en el grupo
`us-east-2_DW9mtheSR`, el cambio de contraseña obligatorio se completó y la sesión quedó abierta
con el nombre en la cabecera. Los cinco archivos estáticos responden 200.

**Las cuatro tarjetas fallan.** «Estado por capa» muestra «no se pudo leer: error 403» y los cinco
KPI muestran «sin dato · error 403». El portal se comporta como debe: un KPI sin dato **nunca**
aparece como cero.

Contra la URL de `estado`, sin navegador de por medio:

```
POST https://<url de estado>.lambda-url.us-east-2.on.aws/
→ 403 Forbidden · x-amzn-ErrorType: AccessDeniedException
{"Message":"Forbidden. Invoking a Function URL requires both the lambda:InvokeFunctionUrl
 and lambda:InvokeFunction permissions."}
```

Lo mismo con la URL de `kpis`, con y sin cabecera `Origin`.

## Lo que esto descarta

La petición **no llega a la función**. El rechazo lo emite Lambda antes de ejecutar nada, así que:

- no es el token de Cognito: `src/controles/jwt.py` devolvería **401**, no 403, y el código del
  portal no produce ningún 403 (no aparece la cadena en `src/portal/`);
- no es CORS: `curl` no aplica CORS y falla igual;
- no aparece en los registros de la función, porque la función no se invoca. **Por eso ninguna
  prueba del código lo detecta y `deploy.sh` termina diciendo «Listo».** Solo se ve desde afuera.

## Lo que ya está bien y no es la causa

Las cuatro funciones tienen exactamente la política que AWS documenta para una URL pública:

| Elemento | Valor medido |
|---|---|
| `AuthType` de la URL | `NONE` en las cuatro |
| Política de recurso | `Principal: "*"`, `Action: lambda:InvokeFunctionUrl` |
| Condición | `StringEquals: {"lambda:FunctionUrlAuthType": "NONE"}` |
| CORS de la URL | el dominio de CloudFront, en las cuatro |

## El intento que falló, y por qué se revierte

Siguiendo el texto del error se agregó un segundo permiso por función con
`Action: lambda:InvokeFunction` y la misma condición. **CloudFormation lo rechazó** y la pila
volvió sola a su estado anterior (`UPDATE_ROLLBACK_COMPLETE`, sin daño):

```
PermisoInvocarPortalEstado  CREATE_FAILED
"FunctionUrlAuthType is only supported for lambda:InvokeFunctionUrl action"
```

Es decir: **la condición que acota el permiso a la URL no se puede usar con
`lambda:InvokeFunction`**. Conceder `lambda:InvokeFunction` a `Principal: "*"` *sin* esa condición
abriría la función a cualquiera que la invoque por la API, no solo por la URL, y eso no se hace.
El cambio se revirtió en el mismo día.

## Qué queda por descartar

La política es la correcta y AWS igual la rechaza, así que la causa está **fuera de la plantilla**:
algún control de la cuenta o de la organización que anula las políticas públicas de Lambda. El
perfil del equipo no puede leerlo y el AWS CLI instalado (2.34.19) no trae el comando que lo
consultaría. **Esto es una hipótesis, no una medición.**

Lo que hay que mirar, y le toca al titular:

1. En la consola, la función `costagas-portal-estado` → *Configuration* → *Permissions*: si hay un
   bloqueo de acceso público activo, se ve ahí.
2. Si la cuenta pertenece a una organización, si una SCP o RCP deniega las invocaciones anónimas.

**Alternativa que no depende de esa respuesta:** dejar de exponer las URL al público y servirlas
detrás de CloudFront con OAC, con `AuthType: AWS_IAM`. Elimina la necesidad de una política
pública y es más seguro que lo que hay hoy. Es un cambio de arquitectura y necesita su propio ADR
antes de tocar la plantilla.

## Estado en que queda el portal

| Parte | Estado |
|---|---|
| Página, estilos y sesión de Cognito | **funcionan**, medido en navegador |
| Subir entrega, estado por capa, KPI y revisión | **no funcionan**: 403 antes de la función |
| `revision_alerta` | sigue vacía: no se puede revisar ninguna alerta |
