# Rotacion de la clave de acceso de ingenieria de datos

- **Fecha:** 2026-11-29 (UTC)
- **Autor:** Wilson Mirano Rios
- **Que cierra:** el hallazgo 1 de
  [auditoria_cierre_coordinacion_2026-11-28.md](../coordinacion/auditoria_cierre_coordinacion_2026-11-28.md):
  un archivo `accessKeys.csv` del usuario `wilson.mirano` se compartio en una conversacion.
- **Costo:** US$ 0.00. IAM no cobra por crear o borrar claves.

## Lo hecho

1. Se confirmo que la clave del CSV era la creada el 2026-10-11, leyendo del archivo **solo el
   identificador**, nunca el secreto.
2. Se roto la clave. Verificado con `aws sts get-caller-identity`, que respondio
   `arn:aws:iam::765656213018:user/wilson.mirano` con la clave vigente.
3. Se borraron las claves anteriores. `aws iam list-access-keys` devuelve **una sola**, activa.
4. Se borro `wilson.mirano_accessKeys.csv` de la carpeta de descargas. Comprobado: el archivo ya
   no existe.

## Lo que se aprendio, que vale para todo el equipo

Hubo que rotar **tres veces**. Las dos primeras claves se quemaron al compartir una captura de
pantalla de la salida de `aws iam create-access-key`, que imprime el secreto en claro. El fallo
no es de la persona: es del comando, que obliga a tener el secreto en pantalla justo cuando uno
esta documentando lo que hace.

La forma que si funciona escribe el secreto directo al perfil y solo imprime el identificador:

```powershell
$k = (aws iam create-access-key --profile costagas | ConvertFrom-Json).AccessKey
aws configure set aws_access_key_id $k.AccessKeyId --profile costagas
aws configure set aws_secret_access_key $k.SecretAccessKey --profile costagas
Remove-Variable k
aws configure get aws_access_key_id --profile costagas
```

Esa pantalla se puede capturar y compartir sin riesgo.

**Detalle operativo:** una clave recien creada tarda unos segundos en valer. El primer
`get-caller-identity` despues de crearla devolvio `InvalidClientTokenId`; el mismo comando
funciono poco despues sin tocar nada. No es un error de configuracion, es la propagacion de IAM.

## Lo que esta rotacion no cubre

Las claves de `svc-dashboard` para Grafana, que son del titular y siguen sin emitirse
([pedido_al_titular.md](../coordinacion/pedido_al_titular.md)). Y el MFA del usuario, que
tambien figura en el pedido y no se activo aqui.
