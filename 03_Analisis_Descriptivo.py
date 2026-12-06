"""EDA reproducible. Al ejecutar, crea automáticamente salidas/descriptivo/*.png y CSV.
Ejecutar: python 03_Analisis_Descriptivo.py
"""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ=Path(__file__).resolve().parent
SALIDA=RAIZ/'salidas'/'descriptivo'
SALIDA.mkdir(parents=True,exist_ok=True)
DATOS=RAIZ/'02_Dataset_Con_ETL.xlsx'
CORTE_ORDEN=['Fair','Good','Very Good','Premium','Ideal']


def estilo():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,
                         'axes.spines.top':False,'axes.spines.right':False,
                         'axes.titleweight':'bold','figure.dpi':120})

def main():
    estilo()
    df=pd.read_excel(DATOS,sheet_name='Datos_ETL')
    assert len(df)>=300 and df.shape[1]>=10 and df.precio_usd.notna().all()
    assert (df[['quilates','precio_usd','largo_mm','ancho_mm','alto_mm']]>0).all().all()
    resumen=df[['quilates','profundidad_pct','tabla_pct','precio_usd','largo_mm','ancho_mm','alto_mm']].describe()
    resumen.to_csv(SALIDA/'estadisticas_descriptivas.csv',encoding='utf-8-sig')
    por_corte=df.groupby('corte',observed=True).agg(
        cantidad=('precio_usd','size'),precio_mediano=('precio_usd','median'),
        precio_medio=('precio_usd','mean'),quilates_median=('quilates','median'))
    por_corte=por_corte.reindex(CORTE_ORDEN)
    por_corte.round(2).to_csv(SALIDA/'resumen_por_corte.csv',encoding='utf-8-sig')
    corr=float(df['quilates'].corr(df['precio_usd']))
    resumen_json={
        'filas':len(df),'columnas':df.shape[1],
        'precio_media_usd':round(float(df.precio_usd.mean()),2),
        'precio_mediana_usd':round(float(df.precio_usd.median()),2),
        'precio_minimo_usd':int(df.precio_usd.min()),
        'precio_maximo_usd':int(df.precio_usd.max()),
        'quilates_mediana':round(float(df.quilates.median()),3),
        'correlacion_quilates_precio':round(corr,4),
        'precio_mediano_por_corte_usd':{str(k):round(float(v),2) for k,v in por_corte.precio_mediano.items()},
        'nota':'Las diferencias por categoría de corte no aíslan el efecto del corte: confunden los quilates y otras propiedades.'}
    (SALIDA/'resumen_descriptivo.json').write_text(json.dumps(resumen_json,indent=2,ensure_ascii=False),encoding='utf-8')
    # Gráfico 1: forma, asimetría y rangos reales.
    fig,ax=plt.subplots(figsize=(9.0,5.1))
    ax.hist(df.precio_usd,bins=36,color='#2F5496',alpha=.88,edgecolor='white')
    ax.axvline(df.precio_usd.median(),color='#B71C1C',ls='--',lw=2,
               label=f'Mediana: US$ {df.precio_usd.median():,.0f}')
    ax.set(title='Distribución del precio de diamantes',xlabel='Precio observado (USD)',ylabel='Cantidad de gemas')
    ax.legend(frameon=False);ax.grid(axis='y',alpha=.2)
    fig.tight_layout();fig.savefig(SALIDA/'01_distribucion_precios.png',dpi=180);plt.close(fig)
    # Gráfico 2: asociación; no es prueba de causalidad.
    fig,ax=plt.subplots(figsize=(9.0,5.1))
    ax.scatter(df.quilates,df.precio_usd,s=12,alpha=.27,color='#2F5496',rasterized=True)
    ax.set(title=f'Quilates y precio (correlación de Pearson = {corr:.2f})',xlabel='Peso (quilates)',ylabel='Precio (USD)')
    ax.grid(alpha=.15);fig.tight_layout();fig.savefig(SALIDA/'02_quilates_vs_precio.png',dpi=180);plt.close(fig)
    # Gráfico 3: perfil por corte, señalar confusión por peso en la interpretación.
    fig,ax=plt.subplots(figsize=(9.0,5.1))
    bars=ax.bar(por_corte.index,por_corte.precio_mediano,color='#3F6B9B',edgecolor='white')
    for b,v in zip(bars,por_corte.precio_mediano):
        ax.annotate(f'{v:,.0f}',(b.get_x()+b.get_width()/2,v),xytext=(0,4),textcoords='offset points',ha='center',fontsize=9)
    ax.set(title='Precio mediano según calidad del corte',xlabel='Categoría de corte',ylabel='Mediana del precio (USD)')
    ax.grid(axis='y',alpha=.15);fig.tight_layout();fig.savefig(SALIDA/'03_precio_por_corte.png',dpi=180);plt.close(fig)
    print(json.dumps(resumen_json,ensure_ascii=False,indent=2))
    print('Gráficos y tablas creados en:',SALIDA)

if __name__=='__main__': main()
