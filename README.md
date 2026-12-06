# Diamond Price Prediction

Proyecto académico de Big Data — Ingeniería en Informática, INACAP (2026).

Análisis y estimación del precio histórico de diamantes mediante un modelo de regresión Random Forest, desde el tratamiento de datos hasta la evaluación del modelo.

## Metodología

- Dataset público [Diamonds](https://ggplot2.tidyverse.org/reference/diamonds.html): 53.940 observaciones.
- Muestreo sistemático: 5.394 registros; 3 descartados por inconsistencias; 5.391 registros válidos.
- Análisis descriptivo y visualización de datos.
- Codificación de variables categóricas y entrenamiento de Random Forest con 220 árboles.
- División 80/20: 4.312 registros de entrenamiento y 1.079 de prueba (semilla 42).
- Comparación con un modelo base que predice la mediana.

## Resultados

| Métrica | Random Forest | Modelo base |
|---|---:|---:|
| R² | 0,9668 | -0,1667 |
| MAE (USD) | 357,92 | 2.790,12 |
| RMSE (USD) | 715,44 | 4.244,25 |
| MAPE | 9,59 % | 104,49 % |

Resultados sobre datos históricos de prueba; no constituyen una tasación comercial ni garantizan rendimiento futuro.

### Precios reales frente a predichos

![Precios reales frente a predichos](salidas/predictivo/01_reales_vs_predichos.png)

### Importancia de variables

![Importancia de variables](salidas/predictivo/03_importancia_variables.png)

## Tecnologías

Python, pandas, NumPy, scikit-learn, Matplotlib y openpyxl. El script original de generación ETL utiliza adicionalmente plotnine y artifact_tool.

## Ejecución

Desde la raíz del repositorio, en Windows:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe 03_Analisis_Descriptivo.py
.venv\Scripts\python.exe 04_Modelo_Predictivo.py
```

Los Excel ya están incluidos. Los dos scripts generan gráficos, tablas y métricas en `salidas/`. No es necesario ejecutar el script ETL para reproducir el análisis y el modelo. Para regenerar los Excel con `00_Construir_Datasets_ETL.py` se requiere plotnine y acceso a artifact_tool; esa etapa no se ha validado en un entorno independiente.

## Estructura

- `00_Construir_Datasets_ETL.py`: muestreo, validación y generación de Excel.
- `01_Dataset_Sin_ETL.xlsx`: muestra original.
- `02_Dataset_Con_ETL.xlsx`: datos tratados y auditoría.
- `03_Analisis_Descriptivo.py`: estadísticas y gráficos.
- `04_Modelo_Predictivo.py`: entrenamiento y evaluación.
- `salidas/`: resultados descriptivos y predictivos.

## Equipo

Proyecto académico grupal: Jorge Olivares, Magdalena Burgos y Manuel Valenzuela.

Fuente de datos: Diamonds de ggplot2, distribuido también mediante plotnine.
