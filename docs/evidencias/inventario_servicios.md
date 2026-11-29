# Inventario de servicios: informe v18, CloudFormation y AWS

**Corte:** 2026-11-28. **Región:** `us-east-2`. **Stack:** `costagas-trujillo`.

El informe v18 se contó desde el texto de `Informe_BigData_CostaGas_Trujillo_v18.pdf` con
`pdfplumber`, una expresión regular por nombre de servicio y páginas en orden. Los conteos son
menciones textuales, no cantidad de recursos. El stack declara **70 recursos lógicos de 24 tipos AWS**;
se contó desde `infra/cloudformation/stack.yaml` y contrastó con `aws cloudformation list-stack-resources`. Los recursos externos al stack se
comprobaron con la CLI del perfil `costagas-titular`. No se consultaron `data/raw/` ni Bronze.

| Servicio | Informe v18: menciones y sección | CloudFormation | Existencia observada en AWS |
|---|---|---|---|
| S3 | 122; 2.1 Arquitectura, 3.2 Ingesta y 3.5 Almacenamiento | 2 `AWS::S3::Bucket` (`Lago`, `BucketPortal`) y 2 políticas | 3 buckets `costagas-*`: lago, portal y código. El bucket de código no es recurso del stack; `deploy.sh` lo crea si no existe. |
| IAM | 22; 3.8 Seguridad y Operación de la plataforma | 10 `AWS::IAM::Role` y 1 `AWS::IAM::OIDCProvider` | 10 roles y proveedor OIDC en la lista del stack. |
| SSM Parameter Store | 9; Operación AWS y parámetro de seudonimización | No hay `AWS::SSM::Parameter` | `/costagas/seudonimo/sal` existe como `SecureString`, versión 3. No se leyó ni imprimió su valor. |
| Secrets Manager | 2; comparación de almacenes para la sal, p. 35 | No hay recurso de Secrets Manager | 0 secretos con prefijo `costagas` en `list-secrets`. El diseño usa Parameter Store. |
| Step Functions | 2; comparación de costo con EventBridge, p. 34 | No hay `AWS::StepFunctions::StateMachine` | 0 máquinas con prefijo `costagas` en `list-state-machines`. |
| EventBridge Rules | 58; 2.1 Arquitectura, 3.2 Ingesta y ambiente automatizado | 2 `AWS::Events::Rule` (`ReglaGlueFallido`, `ReglaSilverActualizado`) | 2 reglas: `costagas-glue-fallido` ENABLED y `costagas-silver-actualizado` DISABLED. |
| EventBridge Scheduler | 31; 3.2 Ingesta y programación de fuentes | 4 `AWS::Scheduler::Schedule` | 4 programas `costagas-*`, los cuatro ENABLED. |
| Glue | 216; 2.1 Arquitectura, procesamiento y operación | 2 `AWS::Glue::Job`, 2 bases, 1 workflow y 2 triggers | Los dos jobs y workflow existen; 2 bases de datos, 2 triggers. El stack está en `UPDATE_ROLLBACK_COMPLETE` al corte. |
| Lambda | 132; 1.1 Resumen, 2.1 Arquitectura, ingesta y portal | 12 funciones, 4 URLs, 7 `EventInvokeConfig`, 6 permisos | 12 funciones en el stack. El despliegue de T1 actualizó el paquete común de las funciones; también alcanzó las funciones Lambda del portal, efecto no deseado que se detalla en el reporte autónomo. |
| Athena | 98; 2.1 Arquitectura, consultas y tablero | 1 `AWS::Athena::WorkGroup` | `costagas-wg` ENABLED; 8 vistas y 15 tablas en `costagas_gold`. También aparece el workgroup `primary`. |
| SQS | 11; Ambiente automatizado: detección, recuperación y aviso | 1 `AWS::SQS::Queue` | 1 cola `costagas-*`. |
| SNS | 23; 2.1 Arquitectura, controles y alertas | 2 topics, 1 policy y 5 `AWS::SNS::Subscription` | 2 topics. CloudFormation registra 5 suscripciones; `sns list-subscriptions` devuelve 4, todas confirmadas. La quinta no aparece en el inventario vivo de SNS. |
| CloudFront | 25; 2.1 Arquitectura y portal web | 1 distribución y 1 OAC | Distribución `E31ZT71M9FPIUI`, estado `Deployed`, habilitada. |
| Cognito | 32; 2.1 Arquitectura y portal web | 1 user pool y 1 cliente | User pool y cliente declarados en el stack. |
| CloudWatch | 12; Despliegue, pruebas y ambiente automatizado | 3 `AWS::CloudWatch::Alarm` | 3 alarmas `costagas-*`. |
| AWS Budgets | 5; control de costos | 1 `AWS::Budgets::Budget` | 1 presupuesto en el stack. |
| Balanceador de carga | 0 | No hay ALB/NLB/Classic Load Balancer | Las API de ELBv2 y ELB Classic devolvieron 0 balanceadores. CloudFront sirve el portal. |
| Kinesis | 5; 1.6 Alcance, sección 2 y 6.4 Proyección | No hay recurso Kinesis | La plantilla no lo implementa. La consulta AWS fue rechazada por una política de organización; la existencia fuera del stack no queda verificada. El informe lo menciona como streaming/proyección y ADR 0031 lo excluye del piloto actual. |
| Redshift | 6; alternativa de consulta y almacenamiento, secciones 2.1 y 3.5 | No hay recurso Redshift | La plantilla no lo implementa. La consulta AWS fue rechazada por una política de organización; la existencia fuera del stack no queda verificada. El informe lo compara como alternativa, no como componente operativo del piloto. |
| API Gateway | 4; alternativa para el portal, p. 35 | No hay recurso de API Gateway | 0 REST API y 0 HTTP API en las dos APIs de consulta. El portal usa URLs de funciones Lambda. |
| EC2 | 12; menciones en contraste de arquitectura y costos | No hay `AWS::EC2::*` | La consulta de instancias devolvió 0. |
| EMR | 6; alternativas de procesamiento y costos | No hay `AWS::EMR::*` | La API de EMR fue rechazada por una política de organización; el estado fuera del stack no queda verificado. |
| KMS | 6; controles y costos de cifrado | No hay `AWS::KMS::*` | No hay alias `alias/costagas*`; el stack usa cifrado S3 AES256. |
| NAT Gateway | 0 en el texto extraíble del PDF | No hay `AWS::EC2::NatGateway` | La consulta de gateways NAT en estado disponible devolvió 0. |
| QuickSight | 7; comparaciones de tablero y costo | No hay recurso de QuickSight | La consulta del servicio no estuvo autorizada o habilitada en la cuenta. |

## Diferencias de conteo del informe

Los conteos previos entregados para la revisión T2 indican Glue 236, Lambda 136, SSM 11 y Step
Functions 4 menciones. La extracción reproducible del PDF v18 en este corte arrojó respectivamente
216, 132, 9 y 2. Los demás conteos de servicios comparables coinciden con esa revisión. Para esta
tabla se conserva el conteo extraído del PDF y se deja visible la discrepancia; el método cuenta
texto extraíble y no texto incrustado en imágenes.

## Desajustes y límites comprobados

- El bucket `costagas-code-upao-g4-2026` existe y se usa para paquetes, pero no es un recurso del
  stack. `deploy.sh` contempla crearlo mediante CLI si no existe.
- El stack registra cinco suscripciones SNS mientras la API de SNS devuelve cuatro confirmadas.
  La quinta fila de CloudFormation no tiene correspondencia en `list-subscriptions`.
- Las APIs de Kinesis y Redshift no permiten comprobar recursos de cuenta por una denegación de
  política de organización. La plantilla no declara recursos de esos servicios.
- T1 no quedó aceptado: el estado del stack es `UPDATE_ROLLBACK_COMPLETE`. CloudFormation rechazó
  cuatro permisos de URL Lambda por incompatibilidad entre `FunctionUrlAuthType` y la acción
  declarada; el cambio de `RolGlue` se canceló durante la reversión. El CI de la punta actual
  `b6b10f4271e6188141a2c2a5a3ea875c6fa05060` terminó en `success` en sus dos check-runs
  (consulta a `commits/<sha>/check-runs`, 2026-11-29 00:13 UTC). T0 encontró el stack en estado
  permitido y el último objeto `_code/` modificado a las 23:50 UTC, más de diez minutos antes.
  No se volvió a desplegar: `deploy.sh` sincroniza el portal y la plantilla todavía contiene los
  cuatro permisos que hicieron fallar el cambio anterior. No se lanzó ningún job Glue.
- En el intento de T1, el script también sincronizó el sitio estático del portal, invalidó
  CloudFront y actualizó las doce funciones Lambda desde el ZIP común inicial. Después se corrigió
  el ZIP en S3 y solo se actualizaron las ocho funciones no relacionadas con el portal; las cuatro
  funciones del portal conservan el paquete anterior. Se registra el efecto para auditoría; no se
  hicieron más escrituras en `portal/` ni en `dashboards/`.
- El objeto S3 `_code/costagas_src.zip` y `_code/glue_gold_job.py` se verificaron por MD5 contra el
  paquete local construido desde el commit `5ebf2b7`. La punta actual de la rama ya cambió a
  `b6b10f4`; esos objetos no representan aún esa punta.

## Comprobaciones CLI reproducibles

```text
aws cloudformation list-stack-resources --stack-name costagas-trujillo --profile costagas-titular --region us-east-2
aws ssm get-parameter --name /costagas/seudonimo/sal --query 'Parameter.{Type:Type,Version:Version}' --profile costagas-titular --region us-east-2
aws secretsmanager list-secrets --filters Key=name,Values=costagas --profile costagas-titular --region us-east-2
aws stepfunctions list-state-machines --profile costagas-titular --region us-east-2
aws scheduler list-schedules --name-prefix costagas --profile costagas-titular --region us-east-2
aws events list-rules --name-prefix costagas --profile costagas-titular --region us-east-2
aws sns list-subscriptions --profile costagas-titular --region us-east-2
aws athena list-table-metadata --catalog-name AwsDataCatalog --database-name costagas_gold --work-group costagas-wg --profile costagas-titular --region us-east-2
aws elbv2 describe-load-balancers --profile costagas-titular --region us-east-2
aws elb describe-load-balancers --profile costagas-titular --region us-east-2
```
