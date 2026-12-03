# Planificador de migración poscuántica

Esta herramienta convierte un inventario y su contexto de negocio en una lista de tareas priorizada y un informe ejecutivo. Ambos se generan localmente con la biblioteca estándar de Python.

## Primeros pasos

Desde una copia del repositorio, con Python 3.10 o posterior en un entorno virtual, ejecute:

```sh
python -m pip install .
pqc-plan --inventory examples/standalone-inventory.csv --context examples/context.csv --out-dir output/first-plan
```

Consulte [el informe](examples/plan/briefing.md) y [las tareas detalladas](examples/plan/backlog.csv). En el ejemplo ficticio, una pasarela de liquidación alcanza la prioridad P1. Su responsable debe confirmar el intercambio de claves y escalar la consulta al proveedor que aún no ha respondido.

Puede usar el CSV de [PQC Inventory Kit](https://github.com/corzosoft/pqc-inventory-kit) o la [plantilla independiente](examples/standalone-inventory.csv). Relacione cada activo con el [archivo de contexto](examples/context.csv) mediante `asset_id`. Indique criticidad, años de confidencialidad, estado del proveedor y fecha prevista. Los activos sin contexto permanecen en el informe con sus incógnitas.

P1 agrupa servicios de criticidad alta o con un horizonte de confidencialidad igual o superior al umbral. P2 incluye, entre los demás, los de criticidad media o desconocida, duración desconocida o proveedor sin respuesta. Los restantes reciben P3. Ajuste el umbral de diez años con `--long-lived-years`. El plan propone tareas que deben validar los responsables de los sistemas.

Repita una ejecución idéntica en el mismo directorio. Para conservar un plan modificado, elija otro directorio de salida. [Documentación técnica](README.md).
