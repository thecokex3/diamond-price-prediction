"""Predicción de precios de diamantes con Random Forest, partición 80/20.
Al ejecutar, crea automáticamente salidas/predictivo/*.png, métricas JSON/CSV y predicciones CSV.
No se usa indice_fuente (ID), ni ninguna variable calculada a partir de precio.
Ejecutar: python 04_Modelo_Predictivo.py
"""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

RAIZ=Path(__file__).resolve().parent
SALIDA=RAIZ/'salidas'/'predictivo'
SALIDA.mkdir(parents=True,exist_ok=True)
TARGET='precio_usd'
NUM=['quilates','profundidad_pct','tabla_pct','largo_mm','ancho_mm','alto_mm']
CAT=['corte','color','pureza']
FEATURES=NUM+CAT

def metricas(y_real,y_pred):
    return {
      'MAE_USD':round(float(mean_absolute_error(y_real,y_pred)),2),
      'RMSE_USD':round(float(np.sqrt(mean_squared_error(y_real,y_pred))),2),
      'R2':round(float(r2_score(y_real,y_pred)),4),
      'MAPE_pct':round(float(np.mean(np.abs((y_real-y_pred)/y_real))*100),2)
    }

def main():
    df=pd.read_excel(RAIZ/'02_Dataset_Con_ETL.xlsx',sheet_name='Datos_ETL')
    assert len(df)>=300 and df[TARGET].gt(0).all() and df[FEATURES+[TARGET]].notna().all().all()
    X=df[FEATURES].copy(); y=df[TARGET].copy()
    X_ent,X_test,y_ent,y_test=train_test_split(X,y,test_size=.20,random_state=42,shuffle=True)
    assert len(X_ent)+len(X_test)==len(df)
    # OneHotEncoder aprende SOLO del set de entrenamiento; impide data leakage por preprocesamiento.
    prep=ColumnTransformer(transformers=[
        ('num','passthrough',NUM),
        ('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),CAT)
    ],remainder='drop')
    modelo=Pipeline([
        ('preprocesador',prep),
        ('regresor',RandomForestRegressor(n_estimators=220,min_samples_leaf=2,max_features=.85,
                                        n_jobs=-1,random_state=42))
    ])
    modelo.fit(X_ent,y_ent)
    pred=modelo.predict(X_test)
    base=DummyRegressor(strategy='median').fit(X_ent,y_ent).predict(X_test)
    met=metricas(y_test,pred);met_base=metricas(y_test,base)
    resultados={'modelo':'RandomForestRegressor','variable_objetivo':TARGET,
       'division':'80% entrenamiento / 20% prueba, aleatoria fija (random_state=42)',
       'n_total':int(len(df)),'n_entrenamiento':int(len(X_ent)),'n_prueba':int(len(X_test)),
       'caracteristicas_predictoras':FEATURES,
       'variables_excluidas':['indice_fuente'],
       'configuracion':{'n_estimators':220,'min_samples_leaf':2,'max_features':0.85,'random_state':42},
       'modelo_metricas':met,'baseline_mediana_metricas':met_base,
       'advertencia':'Resultados de muestra histórica; no constituyen tasación comercial ni garantizan comportamiento en datos futuros.'}
    (SALIDA/'metricas_modelo.json').write_text(json.dumps(resultados,ensure_ascii=False,indent=2),encoding='utf-8')
    evaluacion=X_test.copy()
    evaluacion.insert(0,'precio_real_usd',y_test.to_numpy())
    evaluacion.insert(1,'precio_estimado_usd',np.round(pred,2))
    evaluacion.insert(2,'error_usd',np.round(y_test.to_numpy()-pred,2))
    evaluacion.to_csv(SALIDA/'predicciones_20pct.csv',index=False,encoding='utf-8-sig')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,
                         'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold'})
    # Gráfico 1: ajuste observado vs pronosticado.
    fig,ax=plt.subplots(figsize=(8.7,5.7))
    ax.scatter(y_test,pred,s=13,alpha=.38,color='#2F5496',rasterized=True)
    rango=[min(float(y_test.min()),float(pred.min())),max(float(y_test.max()),float(pred.max()))]
    ax.plot(rango,rango,'--',color='#B71C1C',lw=1.7,label='Predicción perfecta')
    ax.set(xlabel='Precio real (USD)',ylabel='Precio predicho (USD)',title='Random Forest: valores reales frente a predichos')
    ax.legend(frameon=False);ax.grid(alpha=.15)
    fig.tight_layout();fig.savefig(SALIDA/'01_reales_vs_predichos.png',dpi=180);plt.close(fig)
    # Gráfico 2: errores con su signo.
    residuos=y_test.to_numpy()-pred
    fig,ax=plt.subplots(figsize=(8.7,5.3))
    ax.scatter(pred,residuos,s=13,alpha=.40,color='#2F5496',rasterized=True)
    ax.axhline(0,color='#B71C1C',ls='--',lw=1.8)
    ax.set(xlabel='Precio predicho (USD)',ylabel='Error = real - predicho (USD)',title='Residuos sobre el conjunto de prueba')
    ax.grid(alpha=.15);fig.tight_layout();fig.savefig(SALIDA/'02_residuos.png',dpi=180);plt.close(fig)
    # Gráfico 3: importancia por impureza agregada a variable original (no es causalidad).
    nombres=modelo.named_steps['preprocesador'].get_feature_names_out()
    importancias=modelo.named_steps['regresor'].feature_importances_
    agregado={k:0.0 for k in FEATURES}
    for nombre,peso in zip(nombres,importancias):
        if nombre.startswith('num__'):
            campo=nombre.split('num__',1)[1]
        else:
            campo=next((c for c in CAT if nombre.startswith('cat__'+c+'_')),None)
        if campo:agregado[campo]+=float(peso)
    imp=pd.Series(agregado).sort_values(ascending=True)
    imp.to_csv(SALIDA/'importancias_agregadas.csv',header=['importancia_impureza'],encoding='utf-8-sig')
    fig,ax=plt.subplots(figsize=(9.1,5.4))
    ax.barh(imp.index,imp.values,color='#3F6B9B')
    ax.set(xlabel='Importancia relativa (reducción de impureza)',title='Importancia descriptiva de variables en Random Forest')
    ax.grid(axis='x',alpha=.15);fig.tight_layout();fig.savefig(SALIDA/'03_importancia_variables.png',dpi=180);plt.close(fig)
    print(json.dumps(resultados,indent=2,ensure_ascii=False))
    print('Salidas creadas en:',SALIDA)

if __name__=='__main__':main()
