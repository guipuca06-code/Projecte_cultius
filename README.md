# Predicció del rendiment del blat de moro a Espanya

## Resultat

El mapa representa la predicció del **rendiment de la collita del 2016, abans
que comencés la temporada**, amb un **Lasso directe de regularització
α = 0,01**. El model fa servir l'historial de collites i les característiques
fixes de cada regió. Prediu **tones per hectàrea**. Per passar d'aquest
rendiment a tones totals caldria multiplicar-lo per la superfície
collida.

El Lasso va obtenir un **RMSE de 0,966 t/ha** [0,907, 1,044] i un
**error absolut mitjà de 0,692 t/ha** [0,656, 0,780] en les **138 collites
de validació del 2015–2017**. Els claudàtors indiquen l'interval de
confiança del 95 %. En termes pràctics, l'error absolut mitjà va ser
d'uns **692 kg per hectàrea**.

![Mapa de rendiment predit pel Lasso el 2016, amb colors del groc al vermell i les regions sense predicció en gris](mapa_lasso_2016.png)

## 1. La pregunta inicial

La unitat d'estudi era una **regió d'Espanya en un any de collita**.
Volíem saber si les dades observades durant la temporada ajudaven a
predir el rendiment de blat de moro amb antelació. El projecte plantejava
comparar diversos moments de predicció, estudiar quines variables
aportaven informació i veure si el comportament del model canviava
entre regions, en males collites o en anys especialment difícils.
També volíem comprovar si calia un model no lineal, quants anys
d'entrenament feien falta i si la proximitat entre regions podia
millorar la predicció.

La primera idea era fer una predicció al **25 %, 50 %, 75 % i 100 %**
de la temporada. A cada tall, el model podria incorporar el temps
meteorològic, la humitat del sòl i la vegetació que s'haguessin observat
fins llavors. Com més tard es fa un pronòstic, més dades es poden
incorporar, però queda menys temps per actuar. Per això vam acabar
posant a prova també els talls del **0 %, 10 % i 25 %**. Aquests
experiments van canviar l'enfocament del projecte.

## 2. Fonts, qualitat i conjunt de dades

El conjunt original de CY-Bench contenia rendiment anual per regió,
meteorologia i humitat del sòl diàries, sèries de NDVI i FPAR, i
informació fixa sobre el sòl, la màscara de blat de moro, el calendari
de cultiu i la localització. El GeoJSON del projecte conté **59
geometries regionals**, unides a les dades amb el codi `adm_id`.
[Article de CY-Bench](https://essd.copernicus.org/articles/18/3997/2026/) · [Dades de CY-Bench](https://zenodo.org/records/17279151)

El CSV de rendiment original tenia **1.146 registres de 53 regions**
entre **1998 i 2020**. L'auditoria dels nou CSV va trobar **zero nuls,
zero duplicats exactes i zero claus repetides**. Una taula pot tenir
les cel·les completes i, alhora, tenir dates o regions senceres absents.
Per això vam creuar les fonts per regió i any.

| Pas de la neteja | Files restants |
|---|---:|
| Registres originals de rendiment | 1.146 |
| Anys 2003–2020 | 906 |
| Després de retirar el registre invàlid d'ES130 el 2020 | 905 |
| Després d'excloure amb la regla de cobertura original | **864** |

- **Període comú.** Meteorologia, NDVI i FPAR comencen el 2001 als fitxers
  locals. La humitat del sòl comença l'1 de febrer del 2003. Això explica
  l'inici de l'estudi el 2003.
- **Un registre invàlid.** ES130 el 2020 tenia rendiment, superfície
  collida i producció a zero. L'hem retirat. El registre constava entre
  els 865 parells amb cobertura preliminar de la primera auditoria.
- **Cobertura per regió.** ES704, ES706 i ES708 acumulaven **41 registres
  vàlids de rendiment** al període comú, però els faltaven les sèries
  ambientals i alguns predictors fixos, com el calendari o el sòl.
  Van quedar fora del conjunt base.
- **Collites baixes.** Vam conservar els rendiments baixos vàlids.
  Vam marcar **22 mostres** amb superfície collida inferior al **20 %**
  de la mediana dels anys previs de la mateixa regió. La marca
  es va reservar per a una possible prova de robustesa i no es va
  fer servir com a predictor.

Els **864 parells** pertanyien a **50 regions i 18 anys**. Hi havia 582
mostres d'entrenament (2003–2014), 138 de validació (2015–2017) i 144 de
test reservat (2018–2020). La composició canvia segons l'any. Per exemple,
el 2016 hi havia **49 regions** amb cobertura i el 2017, **40**. Dividir
files a l'atzar posaria regions exposades al mateix clima anual a banda
i banda de la partició. Vam mantenir **anys complets** per reproduir
millor com es faria un pronòstic per a un any futur.

### Què vam observar abans de modelar

En les **582 mostres d'entrenament**, el rendiment mitjà era de
**8,51 t/ha** [8,26, 8,76] i la mediana de **9,45 t/ha** [8,99, 9,83].
El **rang interquartílic (RIC)** global era de **5,00 t/ha** [4,35, 5,72].
El RIC és la diferència entre els percentils 75 i 25. Indica l'amplada
de la franja on cau la meitat central dels rendiments. Comparar-lo per
regió ens va permetre veure en quines zones variava més el rendiment
d'un any a l'altre, amb força solapament entre els intervals.

L'ajust sobre les medianes anuals suggeria una pujada d'uns **0,19
t/ha per any** [0,14, 0,24] durant el bloc d'entrenament. Com que les
regions observades poden canviar segons l'any, vam tractar aquesta
tendència com a descriptiva. Amb la regla de Tukey global no sortia
cap valor atípic. Amb la regla per regió en sortien **29** de 15 regions.
Aquestes marques van servir per revisar casos i es van conservar les
collites vàlides.

També vam calcular la correlació de **Spearman**, que compara l'ordre
de dues variables. La superfície regional tenia una correlació de
**0,64** [0,61, 0,66] amb el rendiment i el final previst de la temporada,
de **0,56** [0,54, 0,57]. Són associacions entre les regions observades.
El model posterior va poder triar si aquestes variables aportaven
informació quan hi havia altres predictors disponibles.

## 3. Els dos models de referència

Abans de fer servir variables ambientals, vam establir dos punts de
comparació. Tots dos fan prediccions a partir del rendiment d'anys
**anteriors** de la mateixa regió.

1. **Mitjana històrica.** Prediu el rendiment mitjà observat fins a l'any
   anterior. Si els tres últims rendiments disponibles són 6, 7 i 8
   t/ha, i són tot l'historial, el pronòstic és 7 t/ha.
2. **Tendència lineal.** Ajusta una recta en funció de l'any i
   l'extrapola. Si els 6, 7 i 8 t/ha corresponen a anys consecutius,
   la recta puja 1 t/ha l'any i prediu 9 t/ha l'any següent. Amb un sol
   any previ s'utilitza el seu valor.

| Baseline · validació 2015–2017 | RMSE (t/ha) | MAE (t/ha) | Biaix (t/ha) |
|---|---:|---:|---:|
| Mitjana històrica | 1,386 [1,245, 1,504] | 1,103 [0,974, 1,180] | −0,716 [−0,811, −0,654] |
| Tendència lineal | 1,274 [1,125, 1,486] | 0,958 [0,868, 1,114] | +0,348 [0,217, 0,521] |

La tendència va donar un RMSE **0,112 t/ha inferior** en aquests anys
[−0,192, −0,018], amb **p = 0,25** en el contrast aparellat. Vam
conservar els dos baselines perquè, amb tres anys, el contrast no
donava evidència suficient de diferència i els dos tenien biaixos de
signe oposat.

### Com es llegeixen les mètriques

L'**error de cada predicció** és rendiment predit menys rendiment real.
Per exemple, si prediem 7,64 t/ha i la collita real és de 7,72 t/ha,
l'error és de **−0,08 t/ha** i el model s'ha quedat curt.

| Mètrica | Significat |
|---|---|
| **RMSE** | Arrel de la mitjana dels errors al quadrat. Dona més pes als errors grans. Va ser el criteri principal de selecció. |
| **MAE** | Mitjana del valor absolut de cada error. Expressa la desviació mitjana en t/ha. |
| **R²** | Compara l'error quadràtic amb una referència constant igual a la mitjana observada. |
| **Biaix mitjà** | Mitjana de les restes amb signe. Un valor positiu indica sobreestimació. |
| **RMSE relatiu** | RMSE calculat després de dividir cada error per la mitjana històrica prèvia de la seva regió. |
| **Mediana de l'error absolut** | Mida de l'error central, menys sensible a uns quants errors grans. |

Per als intervals vam fer **1.000 rèpliques de bootstrap per anys
complets**. Quan un any es remostreja, totes les seves regions
hi entren juntes. Les comparacions aparellades apliquen els mateixos
blocs als dos mètodes. Com a contrast addicional, vam permutar el nom
de cada model dins de cada bloc anual i vam recalcular la diferència
de RMSE. Amb tres anys hi ha vuit permutacions i el valor p bilateral
més petit possible és 0,25. Repetir el bootstrap 1.000 vegades
no afegeix anys de clima a la mostra.

## 4. Com funcionaven els talls de temporada

Per a cada regió, el calendari fix indica el dia d'inici (`sos`) i
de final (`eos`). Al tall corresponent a la fracció `f`, es pren
`sos + f × (eos − sos)`. Si una temporada va del dia 120 al 280,
el 25 % correspon al dia 160 i el 50 % al dia 200. Al primer
tall només podem incorporar observacions dins la primera part del
calendari, amb el retard de disponibilitat de cada font.

Vam construir resums regionals com la pluja acumulada, la temperatura
màxima, la humitat mitjana del sòl i la mitjana, el màxim i la pendent
del NDVI. Alguns resums també miraven el darrer quart complet. Els
fitxers guardaven el recompte de dades esperades, observades, absents i
pendents per a cada tall. Les proves de fuita comprovaven que retirar
observacions posteriors al tall donava les mateixes variables.

La data que porta el CSV és diferent de la data en què es pot utilitzar
un producte. Vam aplicar un retard aproximat de **14 dies** a la
meteorologia i vam esperar el final del compost de **vuit dies** del
NDVI. Amb el FPAR consolidat hi havia, a més, un risc de fer servir
processament que coneixia observacions futures. La regla conservadora
d'uns tres mesos deixava el FPAR buit als primers talls. El vam
reservar per a una comparació retrospectiva explícita.
[Fitxa del NDVI](https://github.com/WUR-AI/AgML-CY-Bench/tree/main/data_preparation/global_ndvi_MOD09CMG) · [Mètode de producció del FPAR](https://essd.copernicus.org/articles/18/309/2026/)

En l'auditoria anual original, **166 dels 864 parells regió–any** tenien
almenys una data de NDVI absent. La posició del buit importava més
que el recompte anual. Per exemple, si faltava el dia del pic de
verdor, el màxim observat podia quedar massa baix. La pauta de
vuit dies també va revelar un possible buit comú, el **5 d'agost
del 2018**, que no apareixia al fitxer de cap regió. Amb la regla de
disponibilitat, al tall del 25 % **ES709 el 2010** va quedar sense
NDVI utilitzable i **cinc mostres** no tenien prou punts per calcular
una pendent. Les files es van conservar i els descriptors absents
només s'imputaven amb valors apresos a l'entrenament.

## 5. Per què vam deixar els talls en segon pla

Primer vam entrenar un Ridge per a cadascun dels quatre talls inicials.
Ridge afegeix al criteri d'error una penalització pels **quadrats dels
coeficients**. Aquesta regularització ajuda quan diversos predictors
tenen informació semblant. El Ridge directe va donar **0,974 t/ha** al
25 % i **0,967 t/ha** al 50 %. L'avantatge puntual era de només
**0,007 t/ha** i els intervals se solapaven. Als talls del 75 % i del
100 %, el RMSE puntual tornava a pujar a **0,982** i **0,988 t/ha**.

Això va motivar una pregunta més concreta. **Si volem informar una
decisió primerenca, quant guanyem respecte a predir abans de començar?**
Vam provar el 0 % i el 10 % i els vam comparar amb el mateix 25 %.
El 0 % incorpora historial i dades fixes, el 10 % obre una finestra
d'uns 19 dies de temporada i el 25 %, d'uns 48 dies. Els dies són
medians sobre les 138 mostres de validació.

| Tall | Dies de temporada inclosos | Ridge directe · RMSE (t/ha) | Ridge relatiu · RMSE (t/ha) |
|---|---:|---:|---:|
| 0 % | 0 | 0,974 [0,898, 1,067] | 0,966 [0,761, 1,148] |
| 10 % | 19 | 0,975 [0,909, 1,081] | 0,979 [0,761, 1,172] |
| 25 % | 48 | 0,974 [0,896, 1,085] | 0,976 [0,762, 1,162] |

**Gràfic de l'error del Ridge directe als talls primerencs.** Els punts
són les estimacions de RMSE i els traços, els intervals del 95 %.
La visualització és aproximada i la taula dona els valors exactes.

```text
                  0,85     0,90     0,95     1,00     1,05     1,10 t/ha
                    |--------|--------|--------|--------|--------|
0 %                          ├────────────●────────────────┤
10 %                           ├───────────●──────────────────┤
25 %                         ├────────────●────────────────────┤
```

En l'experiment aparellat amb Ridge directe, esperar del 0 % al 25 %
canviava l'RMSE en **+0,001 t/ha** [−0,013, +0,017], amb **p = 1,00**.
És a dir, les primeres dades de temporada no van aportar una reducció
clara de l'error en els tres anys observats. Això no resol la mateixa
pregunta per a tots els models, tots els anys o tots els usos agrícoles.
Per al nostre objectiu, va justificar prioritzar **la predicció
abans de començar la temporada** i reservar la comparació de talls
com a experiment secundari. Una prova específica amb i sense NDVI
podria reprendre's si es tornés a plantejar un pronòstic dins de
temporada.

## 6. Cinc famílies de models al 0 %

Una vegada fixat el moment de predicció, vam comparar **Ridge, Lasso,
Random Forest, SVR i XGBoost**. Tots van rebre la mateixa informació de
pretemporada, amb **les coordenades reservades** per estudiar-ne
l'aportació en un pas posterior. Els models globals feien servir
les mateixes collites per ajustar-se i avaluar-se.

- **Ridge** fa una combinació lineal i redueix els pesos amb una
  penalització quadràtica.
- **Lasso** també fa una combinació lineal, però penalitza els valors
  absoluts dels pesos i pot deixar-ne alguns a zero.
- **Random Forest** combina les prediccions de molts arbres amb
  subconjunts de dades i variables.
- **SVR** amb nucli RBF permet ajustar relacions corbes entre els
  predictors i el rendiment.
- **XGBoost** afegeix arbres successivament per corregir els errors
  dels ajustos anteriors.

Vam provar dos objectius. El **directe** aprèn el rendiment en t/ha.
El **relatiu** aprèn la desviació respecte a la mitjana històrica
regional. Si la mitjana és de 8 t/ha i la desviació prevista és
−10 %, la predicció final és `8 × (1 − 0,10) = 7,2 t/ha`.
Tots dos competeixen en la mateixa escala després de fer la conversió.

Els hiperparàmetres es van triar mitjançant **validació cronològica
interna**. Vam predir el 2009 amb dades fins al 2008, després el 2010
amb dades fins al 2009, i vam repetir-ho fins al 2014. Les decisions
d'imputació, escalat i ajust es recalculaven amb els anys anteriors
de cada partició. Les configuracions es van avaluar després en el
2015–2017, amb el model fix. Els models amb aleatorietat es van repetir
amb cinc llavors a la validació final del bloc.

| Família | Millor variant observada | RMSE de validació (t/ha) |
|---|---|---:|
| Lasso | Relativa | **0,939 [0,801, 1,079]** |
| Ridge | Relativa | 0,942 [0,806, 1,078] |
| XGBoost | Directa | 0,992 [0,898, 1,174] |
| Random Forest | Directa | 1,000 [0,897, 1,167] |
| SVR | Directa | 1,024 [0,954, 1,171] |

La diferència entre el Lasso relatiu i el Ridge relatiu era de només
**−0,003 t/ha** [−0,005, 0,000], amb **p = 0,50**. Els models més
flexibles tampoc van aportar una millora clara sobre els lineals
en aquests tres anys. Això feia raonable escollir un model senzill
perquè després fos més fàcil atribuir possibles canvis a la part
espacial.

**Gràfic del RMSE puntual de validació.** Cada bloc representa
aproximadament 0,05 t/ha i les barres parteixen de zero. Per veure
la incertesa, cal llegir els intervals de les taules.

```text
Lasso relatiu       ███████████████████             0,939
Ridge relatiu       ███████████████████             0,942
Lasso directe       ███████████████████             0,966
XGBoost directe     ████████████████████            0,992
Random Forest dir.  ████████████████████            1,000
SVR directe         ████████████████████            1,024
Tendència lineal    █████████████████████████       1,274
Mitjana històrica   ████████████████████████████    1,386
```

## 7. Per què el mapa fa servir Lasso directe amb α = 0,01

El Lasso relatiu va tenir el menor error puntual de tots els candidats.
Però es va escollir el **Lasso directe** perquè prediu la magnitud
que s'ha de mostrar al mapa, té una interpretació més immediata i
l'estimació del seu RMSE era menys variable al remostrejar els anys.
La comparació d'aquests intervals és descriptiva i només es basa en
tres anys.

| Família | Directe · RMSE (t/ha) | Relatiu · RMSE (t/ha) |
|---|---:|---:|
| Lasso | 0,966 [0,907, 1,044] | 0,939 [0,801, 1,079] |
| Ridge | 0,972 [0,923, 1,070] | 0,942 [0,806, 1,078] |

**α = 0,01** va ser el valor de regularització del Lasso directe
escollit amb els anys interns d'entrenament. El valor pot semblar
petit, però la seva força depèn de l'escala. Vam estandarditzar
les variables numèriques i el rendiment per a l'ajust i vam comprovar
què passava amb tres valors d'α.

| α | Coeficients exactament a zero sobre 12 |
|---:|---:|
| 0,001 | 1 |
| **0,01** | **6** |
| 0,1 | 10 |

També vam entrenar una **regressió lineal ordinària** amb els mateixos
predictors i les mateixes mostres, sense penalització. Així vam
comprovar si deixar alguns coeficients a zero feia perdre capacitat
predictiva.

| Model | RMSE dins de mostra | RMSE intern | RMSE de validació | MAE de validació |
|---|---:|---:|---:|---:|
| **Lasso directe** | 1,106 [0,965, 1,246] | 1,283 [1,101, 1,467] | **0,966 [0,907, 1,044]** | **0,692 [0,656, 0,780]** |
| Lineal ordinària | 1,098 [0,961, 1,234] | 1,291 [1,106, 1,469] | 0,973 [0,918, 1,071] | 0,701 [0,640, 0,806] |

Les quatre columnes d'error d'aquesta taula són en t/ha. La diferència
de validació **lineal menys Lasso** és de **+0,007 t/ha** [−0,038,
+0,034], amb **p = 1,00**. En aquests anys, el Lasso conserva un error
semblant simplificant els pesos. Aquesta és la raó per fer-lo servir
com a model de referència per a les comparacions espacials futures.

En les 138 mostres de validació, el rendiment mitjà observat era
de **9,39 t/ha** i la mediana, de **10,51 t/ha**. Els **692 kg/ha**
d'error absolut mitjà del Lasso equivalen a aproximadament el **7,4 %**
d'aquell rendiment mitjà. Aquest percentatge posa l'error en context.
El RMSE relatiu de sota es calcula separadament, normalitzant cada
error amb la mitjana prèvia de la regió.

| Mètrica complementària del Lasso directe | Validació i IC del 95 % |
|---|---:|
| R² | 0,919 [0,890, 0,929] |
| Biaix (t/ha) | +0,082 [+0,032, +0,127] |
| RMSE relatiu (%) | 17,766 [12,847, 23,757] |
| Mediana de l'error absolut (t/ha) | 0,432 [0,368, 0,528] |

## 8. Quines dades fa servir el model final

L'ajust rep **10 variables originals**. El drenatge genera una columna
indicadora per a cadascuna de les tres classes, de manera que s'arriba
a **12 coeficients**. Lasso decideix els pesos durant l'entrenament.

| Variable del model | Què mesura | Pes a l'ajust final |
|---|---|---|
| `sos` i `eos` | Inici i final previstos de la temporada | Zero en totes dues |
| `crop_area` | Superfície absoluta de blat de moro de la màscara | Zero |
| `crop_area_percentage` | Percentatge de la regió ocupat per blat de moro | Actiu |
| `region_area` | Superfície total de la regió | Actiu |
| `awc` | Capacitat del sòl de retenir aigua disponible | Actiu |
| `bulk_density` | Densitat aparent del sòl | Zero |
| `drainage_class` | Indicadors de les classes de drenatge 4, 5 i 6 | Actiu l'indicador de classe 5 |
| `yield_mean_prev` | Mitjana de les collites disponibles d'anys anteriors | Actiu |
| `yield_prev_year` | Rendiment de l'any immediatament anterior | Actiu |

Les **sis entrades actives** es refereixen a aquest ajust concret.
Si canviessin els anys o s'afegissin les coordenades, els coeficients
podrien canviar. La correlació o el pes d'una columna serveixen per
descriure el model i no demostren que aquell factor causi el canvi en
rendiment.

El CSV final guarda les claus regió–any, el rendiment i les **vuit
variables fixes**. El script calcula les altres dues variables,
d'historial, abans d'entrenar. La mitjana prèvia només inclou collites
d'anys anteriors. Si falta exactament l'any anterior, aquell predictor
queda buit i la seva imputació es calcula amb l'entrenament. De les
582 mostres originals del bloc d'entrenament, **50** no tenien cap
collita prèvia de la regió. L'ajust en fa servir **532**. El CSV
conté les 50 files inicials perquè els seus rendiments sí que són
necessaris com a historial de collites posteriors.

## 9. Del rendiment pronosticat al color

El 2015 i el 2016 tenien **49 prediccions regionals** cadascun. El 2017
en tenia **40**. Vam triar **2016** perquè és l'any més recent entre els
que tenien més cobertura. Les prediccions del 2016 es mouen entre **2,57
i 13,24 t/ha**. L'escala de la llegenda, **2–14 t/ha**, cobreix el rang
dels tres anys de validació i es pot reaprofitar quan es dibuixa un
d'aquests altres anys.

Cada regió rep un únic color a partir del seu valor de Lasso. **Groc**
vol dir rendiment més baix, passant pel **taronja** fins al **vermell**
per als rendiments més alts. El **gris** indica una regió sense
predicció en aquella validació. El codi projecta els polígons per
dibuixar-los i els uneix amb les prediccions per `adm_id`. La projecció
serveix per representar la geometria. El model usa les variables de
la secció anterior i **cada regió manté el seu valor, sense
suavització ni ponderació entre veïns**. Les Canàries tenen un
requadre amb la mateixa escala de color.

| Per què el mapa té deu regions grises | Codis |
|---|---|
| Sense cap rendiment al CSV original | ES531, ES532, ES533, ES630, ES640, ES703 |
| Amb rendiment en altres anys i sense registre el 2016 | ES211 |
| Amb rendiment el 2016 i absència de predictors necessaris segons el criteri de cobertura | ES704, ES706, ES708 |

El gris no equival a zero tones per hectàrea. El mapa reflecteix la
cohort de validació i per això no omple les regions sense els
registres necessaris. A ES211, per exemple, un pronòstic operatiu
podria ser possible si els predictors ja fossin disponibles.
Aquesta predicció quedaria fora de la validació del 2016 perquè en
falta el rendiment real.

## 10. Reproducció amb els fitxers mínims

| Fitxer | Funció |
|---|---|
| [`dades_lasso.csv`](dades_lasso.csv) | 720 files netes de 50 regions del 2003–2017. És la unió de la cohort seleccionada i de les dades estàtiques requerides. |
| [`ES_regions.geojson`](ES_regions.geojson) | Polígons de les 59 regions per dibuixar el mapa. |
| [`mapa_lasso.py`](mapa_lasso.py) | Calcula l'historial, ajusta el Lasso, prediu els tres anys de validació i dibuixa el mapa. |
| [`mapa_lasso_2016.png`](mapa_lasso_2016.png) | Figura final amb l'escala groc–vermell. |
| [`README.md`](README.md) | Origen de la cohort, experiments, decisions i limitacions. |

En PowerShell, des de la carpeta del projecte:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pandas numpy scikit-learn matplotlib pyproj
.\.venv\Scripts\python.exe -B mapa_lasso.py
```

El programa torna a entrenar el Lasso amb anys fins al 2014 i
regenera `mapa_lasso_2016.png`. Opcionalment, `--any 2015` o
`--any 2017` permet representar les altres dues collites de
validació. Per conservar la figura original i desar una còpia en un
altre lloc, es pot passar `--sortida` amb el camí desitjat.

La versió mínima s'ha verificat comparant **les 138 prediccions** amb
les de l'experiment anterior. La diferència numèrica màxima va ser de
**3,6 × 10⁻¹⁵ t/ha** i el mapa verificat tenia **els mateixos píxels**
que la figura de referència. En altres entorns, la versió de Matplotlib
o la tipografia poden canviar la rasterització sense canviar les
prediccions.

### Dades completes i distàncies

- [`dades_completes.sqlite`](dades_completes.sqlite) reuneix els **nou
  CSV originals de CY-Bench**, la taula neta `dataset_base` i les taules
  de variables dels talls `tall_0`, `tall_10`, `tall_25`, `tall_50`,
  `tall_75` i `tall_100`. Les taules originals tenen el prefix
  `cybench_`. Això manté la freqüència original de cada font i les
  columnes que es van preparar per als altres models. La taula `fonts`
  indica de quin fitxer prové cadascuna i quantes files té.
- [`dades_lasso_distancies.csv`](dades_lasso_distancies.csv) conserva les
  **720 files** i les **11 columnes originals** de `dades_lasso.csv`.
  Afegeix 50 columnes, una per regió del model. Per exemple,
  `dist_km_ES111` indica la distància entre la regió de la fila i ES111.
  La distància és en **quilòmetres**, amb tres decimals, i es repeteix
  cada any per a la mateixa regió. S'ha calculat la distància geodèsica
  sobre WGS84 amb la latitud i longitud de `cybench_location`.
  Cada regió és a zero quilòmetres d'ella mateixa i les distàncies
  són simètriques.

El mapa es continua reproduint a partir dels fitxers mínims de la
taula anterior. Les distàncies queden disponibles per a la comparació
espacial posterior. Les files de test es consulten a la base completa
per a [l'avaluació del Lasso al test](#13-avaluació-en-el-test-20182020).

Per veure el contingut de SQLite o consultar un tall concret:

```sql
SELECT taula, fitxer_original, files FROM fonts ORDER BY taula;

SELECT adm_id, harvest_year, yield, ndvi_mean
FROM tall_25
WHERE split = 'train' AND harvest_year = 2014;
```

## 11. Què es pot concloure del mapa

En els anys de validació, vam obtenir prediccions útils abans de
començar la temporada amb un model lineal relativament senzill.
L'experiment amb Ridge no va donar motius prou clars per esperar fins
al 25 % o més, i va ajudar a justificar el canvi de pregunta cap a
la pretemporada. El Lasso directe, amb sis coeficients actius, manté
un error de validació semblant al de mínims quadrats.

Les dades provenen només de blat de moro a Espanya i el conjunt de
validació té tres anys. Els predictors d'historial suposen que el
rendiment de l'any anterior ja s'ha publicat quan es pronostica.
Les capes de sòl, calendari i màscara s'apliquen retrospectivament.
Els fitxers disponibles no documenten la data de publicació de
cadascuna de les seves versions històriques. El conjunt de test del
2018–2020 s'ha avaluat en un pas separat del mapa de validació.

El mapa és la referència de la versió **sense coordenades**. Una
comparació espacial posterior podria ajustar el mateix Lasso amb
latitud i longitud i, en un pas separat, combinar la predicció
pròpia amb les prediccions de les regions properes del mateix any.
La distància determinaria els pesos i la validació decidiria quanta
influència donar als veïns. Això permetria comprovar si incorporar la
proximitat redueix l'error. El resultat de test de la secció 13 queda
com a referència de la versió sense coordenades.

## 12. Detall de la regularització del Lasso directe

### RMSE per valor d’α

El model prediu al 0 % de temporada i treballa sense coordenades. El
RMSE s’expressa en t/ha i els claudàtors indiquen l’interval de
confiança del 95 %, calculat amb 1.000 rèpliques de bootstrap per anys
complets. La validació interna recull prediccions cronològiques de
294 collites del 2009–2014. La validació ampliada del 2015–2018 en
recull 187 de 50 regions, amb el model ajustat fins al 2014.

| α | RMSE en validació interna (2009–2014) | RMSE en validació ampliada (2015–2018) |
|---:|---:|---:|
| 0,0001 | 1,291 [1,106–1,469] | **1,2037 [0,929–1,540]** |
| 0,0003 | 1,290 [1,106–1,469] | 1,2040 [0,928–1,541] |
| 0,001 | 1,289 [1,105–1,468] | 1,2051 [0,925–1,547] |
| 0,003 | 1,287 [1,102–1,467] | 1,2130 [0,924–1,566] |
| **0,01** | **1,283 [1,101–1,467]** | 1,2258 [0,932–1,600] |
| 0,03 | 1,284 [1,101–1,472] | 1,2559 [0,941–1,653] |
| 0,1 | 1,333 [1,149–1,517] | 1,3437 [0,999–1,761] |

El valor escollit originalment és **α = 0,01**, que dona el RMSE més
baix en la validació interna. A la validació ampliada, el mínim
puntual és amb **α = 0,0001**, uns **0,022 t/ha** per sota de
0,01. Els intervals se solapen àmpliament. La taula compara els ajustos
i el model del mapa continua amb α = 0,01.

### Coeficients exactament a zero amb α = 0,01

En l’ajust final, **6 dels 12 coeficients** queden a zero.

| Columna amb pes zero | Què representa |
|---|---|
| `sos` | Dia previst d’inici de la temporada |
| `eos` | Dia previst de final de la temporada |
| `crop_area` | Superfície absoluta de blat de moro |
| `bulk_density` | Densitat aparent del sòl |
| `drainage_class_4` | Indicador de drenatge de classe 4 |
| `drainage_class_6` | Indicador de drenatge de classe 6 |

## 13. Avaluació en el test 2018–2020

El **Lasso directe amb α = 0,01** obté un **RMSE de 1,475 t/ha**
(IC del 95 % **[1,199–1,763]**) sobre **144 collites de 50 regions**.
Vam mantenir fix l'ajust amb les mateixes 532 mostres d'entrenament
fins al 2014 i la mateixa preparació de variables. Això permet avaluar
el model que ja havíem triat sense ajustar-lo als resultats de test.

| Any de test | Mostres | RMSE (t/ha) |
|---|---:|---:|
| 2018 | 49 | 1,763 |
| 2019 | 50 | 1,387 |
| 2020 | 45 | 1,199 |
| **2018–2020** | **144** | **1,475 [1,199–1,763]** |

L'interval global s'ha calculat amb 1.000 rèpliques de bootstrap
per anys complets i llavor 42. Cada fila anual descriu només
una temporada. El RMSE del test és més alt que el de validació
(0,966 t/ha). Dins del test, el 2018 té l'error més alt.
Amb tres anys de test, la variabilitat observada entre temporades
limita el que podem generalitzar.

Els predictors d'historial només utilitzen rendiments d'anys
anteriors al que es prediu. Per exemple, l'historial del 2019 pot
incloure el 2018 si el resultat ja s'ha publicat. Les collites
del test només es fan servir per actualitzar l'historial dels
anys posteriors i per calcular l'error. L'avaluació no canvia els
coeficients ni el valor d'α.

Per reproduir el test amb el mateix entorn de Python:

```powershell
python -B mapa_lasso.py --test
```

### Per què ha pujat l’RMSE?

| Diagnòstic (t/ha) | Validació 2015–2017 | Test 2018–2020 |
|---|---:|---:|
| MAE del Lasso | 0,692 [0,656–0,780] | 1,040 [0,886–1,268] |
| Biaix mitjà del Lasso | +0,082 [+0,032 a +0,127] | −0,218 [−0,505 a −0,028] |
| RMSE de la mitjana històrica regional | 1,386 [1,245–1,504] | 1,792 [1,655–1,936] |

Els claudàtors són intervals del 95 % amb bootstrap per anys complets.
Els errors absoluts de més de 2 t/ha passen de **6 de 138** a **22 de 144**.
El **2018** concentra **11** d’aquests 22 casos i aporta el **48,6 % de
l’error quadràtic total** del test. Les cinc prediccions amb més error
absolut aporten el **33,7 %** de l’error quadràtic. Per això l’RMSE,
que dona més pes als errors grans, puja de manera marcada. El MAE
també puja, de manera que la diferència es veu en la desviació mitjana.

El cas més extrem és **ES130 el 2019**, amb una predicció de **7,36 t/ha**
i un rendiment registrat d’**1,50 t/ha**. La superfície d’aquell registre
ja s’havia marcat per revisar durant la neteja. El cas es conserva al
test perquè compleix els criteris de validesa fixats abans d’avaluar.

La mitjana històrica també empitjora al test. Això indica que la pujada
d’error no es limita al Lasso. Amb aquestes dades no podem identificar
la causa agronòmica ni quantificar quina part del canvi prové de tenir
l’ajust congelat al 2014. Per continuar, es manté aquest resultat com
a referència. Els ajustos de la comparació espacial s’han de decidir
amb la validació, sense escollir paràmetres que millorin aquests casos
després d’haver vist el test.

## 14. Reentrenament del Lasso fins al 2018

Vam repetit l’ajust amb **α = 0,01** i el mateix conjunt de predictors,
però incorporant les collites del **2015 al 2018** a l’entrenament.
L’ajust va passar de **532 a 719 mostres amb historial**. Vam tornar
a ajustar la imputació i l’escalat amb aquest bloc ampliat. El 2019
i el 2020 es van fer servir per avaluar les prediccions. L’historial
de cada fila només inclou collites d’anys previs al pronòstic.

Abans de reentrenar, vam calcular l’error de la **validació ampliada
del 2015 al 2018** amb l’ajust congelat al 2014. El RMSE és de
**1,226 t/ha** [0,932–1,600] sobre **187 collites de 50 regions**.
L’interval del 95 % s’ha calculat amb 1.000 rèpliques de bootstrap
per anys complets. La validació del 2015–2017 donava **0,966 t/ha**.
Incorporar el 2018, amb un RMSE anual d’**1,763 t/ha**, eleva el
resultat conjunt. Posteriorment, aquests quatre anys passen a
formar part de l’ajust ampliat.

| Període avaluat | Mostres | RMSE ajust fins al 2014 (t/ha) | RMSE ajust fins al 2018 (t/ha) |
|---|---:|---:|---:|
| 2019 | 50 | 1,387 | 1,375 |
| 2020 | 45 | 1,199 | 1,235 |
| **2019–2020** | **95** | **1,301 [1,199–1,387]** | **1,311 [1,235–1,375]** |

Els claudàtors indiquen l’IC del 95 % amb 1.000 rèpliques de
bootstrap per anys complets. La diferència aparellada global
(ajust fins al 2018 menys ajust fins al 2014) és de **+0,010 t/ha**
[−0,012 a +0,037]. Reentrenar millora lleugerament el 2019 i
empitjora el 2020. Amb dos anys observats, no hi ha prou evidència
per dir que el reentrenament redueixi l’error.

La baixada respecte dels **1,475 t/ha** del test 2018–2020 s’explica
perquè la comparació nova avalua uns anys diferents. Només traient
el 2018 de l’avaluació, l’ajust original del 2014 ja baixa a
**1,301 t/ha**. Aquest reentrenament és una comprovació retrospectiva,
ja que els rendiments del 2019 i del 2020 s’havien consultat en el
test original.

Per reproduir l’ajust ampliat:

```powershell
python -B mapa_lasso.py --test --entrena-fins 2018
```

## 15. Què aporta la penalització en la validació ampliada?

Vam comparar un ajust per mínims quadrats amb dos Lasso. Tots tres van
rebre els mateixos predictors, es van entrenar fins al 2014 i es van
avaluar sobre les mateixes 187 collites del 2015–2018.

| Model | RMSE de validació (t/ha) | IC del 95 % |
|---|---:|---:|
| Regressió lineal ordinària | 1,20370 | 0,930–1,539 |
| Lasso amb α = 0,0001 | 1,20371 | 0,929–1,540 |
| Lasso amb α = 0,01 | 1,22575 | 0,932–1,600 |

Els intervals s’han calculat amb 1.000 rèpliques de bootstrap per anys
complets. Lasso amb α = 0,0001 i mínims quadrats donen pràcticament
el mateix error. La diferència aparellada del Lasso amb α = 0,01
respecte de la regressió lineal és de **+0,022 t/ha** [−0,031 a
+0,057], amb **p = 0,625** en el contrast exacte per anys. Amb les
quatre temporades observades, no hi ha prou evidència que regularitzar
millori el RMSE. El Lasso amb α = 0,01 continua oferint un ajust amb
sis coeficients actius. El mapa conserva l’ajust ja documentat.

## 16. Ridge en la validació ampliada

Vam provar Ridge directe amb els mateixos predictors de pretemporada,
sense coordenades, i les mateixes 187 collites de validació del
2015–2018. Ridge aplica una penalització quadràtica als coeficients.
L’α de Ridge té una escala diferent del de Lasso. La imputació i
l’escalat es van ajustar amb els anys d’entrenament de cada partició.

| α de Ridge | RMSE intern 2009–2014 (t/ha) | RMSE de validació 2015–2018 (t/ha) |
|---:|---:|---:|
| 0,01 | 1,291 [1,106–1,469] | 1,204 [0,930–1,539] |
| 0,1 | 1,290 [1,105–1,468] | 1,204 [0,930–1,539] |
| 1 | 1,287 [1,101–1,467] | 1,202 [0,929–1,536] |
| **10** | **1,280 [1,092–1,463]** | 1,194 [0,929–1,519] |
| 30 | 1,296 [1,113–1,475] | **1,191 [0,939–1,506]** |
| 100 | 1,383 [1,217–1,549] | 1,229 [0,989–1,535] |
| 300 | 1,628 [1,472–1,773] | 1,411 [1,179–1,710] |
| 1.000 | 2,178 [2,046–2,310] | 1,928 [1,694–2,193] |

Els claudàtors indiquen IC del 95 % amb 1.000 rèpliques de bootstrap
per anys complets. La selecció interna tria **α = 10**. El mínim
puntual de la validació ampliada és amb α = 30 i correspon a una
comparació exploratòria.

El Ridge triat redueix l’RMSE observat en **0,009 t/ha** respecte a
la regressió lineal (diferència aparellada [−0,020 a +0,002],
**p = 0,375**) i en **0,031 t/ha** respecte al Lasso amb α = 0,01
([−0,076 a +0,027], **p = 0,625**). Amb quatre anys de validació,
les dades suggereixen un avantatge petit del Ridge, sense prou
evidència per confirmar-lo. Aquesta comparació manté el model del
mapa i els resultats previs de test.

## 17. Tots els models en la validació 2015–2018

Vam repetir la comparació al 0 % de temporada i sense coordenades,
amb **532 mostres d’entrenament fins al 2014** i les mateixes
**187 collites de validació de 50 regions**. Vam conservar els
hiperparàmetres seleccionats abans d’ampliar la validació, inclosos
els α de Lasso directe (0,01) i relatiu (0,003) i els de Ridge
directe (10) i relatiu (1). Així podem comparar l’efecte d’incloure
el 2018 sense reajustar els models als seus resultats.

| Model | Directe · RMSE i IC del 95 % (t/ha) | Relatiu · RMSE i IC del 95 % (t/ha) |
|---|---:|---:|
| Lasso | 1,226 [0,932–1,600] | **1,065 [0,868–1,267]** |
| Ridge | **1,194 [0,929–1,519]** | 1,069 [0,871–1,273] |
| XGBoost | 1,215 [0,907–1,535] | 1,120 [0,918–1,307] |
| Random Forest | 1,245 [0,923–1,597] | 1,129 [0,929–1,314] |
| SVR | 1,203 [0,958–1,470] | 1,136 [0,919–1,333] |
| Regressió lineal ordinària | 1,204 [0,930–1,539] | — |
| Tendència lineal regional | 1,305 [1,177–1,432] | — |
| Mitjana històrica regional | 1,461 [1,305–1,599] | — |

Els intervals s’han calculat amb 1.000 rèpliques de bootstrap per
anys complets. Random Forest i XGBoost fan la mitjana de les
prediccions de cinc llavors (42, 101, 202, 303 i 404). La desviació
típica de l’RMSE entre llavors és de 0,025 i 0,010 t/ha per a Random
Forest directe i relatiu, i de 0,006 i 0,013 t/ha per a XGBoost.

El **Lasso relatiu** té el menor RMSE i el **Ridge directe** és el
primer si ens limitem a predir directament t/ha. La diferència
aparellada entre Lasso relatiu i Ridge relatiu és de **−0,004 t/ha**
[−0,006 a −0,001], amb **p = 0,25** en el contrast exacte per anys.
Respecte al Lasso directe, la diferència és de **−0,161 t/ha**
[−0,332 a +0,036], amb **p = 0,50**. Amb quatre anys, la
classificació és descriptiva. El 2018, el Lasso relatiu dona un RMSE
d’**1,358 t/ha** i el directe d’**1,763 t/ha**, mentre que el 2015
el directe havia donat menys error. El test 2019–2020 es manté com
a referència dels ajustos ja avaluats.

## 18. Ridge com a model de referència

Per continuar el projecte hem escollit **Ridge directe al 0 %**, que
obté el millor resultat puntual entre els models directes de la
validació ampliada. Conservem **α = 10**, triat amb els anys interns
del 2009–2014. El mínim amb α = 30 es va observar en consultar la
validació del 2015–2018 i forma part de la comparació exploratòria.
La taula completa és a la [secció 16](#16-ridge-en-la-validació-ampliada).
El mapa del 2016 documentat en aquest README correspon a l’ajust Lasso.

### Coeficients de Ridge amb α = 10 i α = 30

Els dos ajustos fan servir les 532 mostres d’entrenament fins al
2014. Les variables numèriques s’han estandarditzat amb
l’entrenament. Els indicadors de drenatge prenen els valors 0 i 1.

| Variable | β amb α = 10 | β amb α = 30 |
|---|---:|---:|
| `sos` | −0,00845 | −0,01781 |
| `eos` | −0,08371 | −0,05614 |
| `crop_area` | −0,10680 | −0,07363 |
| `crop_area_percentage` | +0,16632 | +0,13728 |
| `region_area` | +0,21896 | +0,24974 |
| `awc` | +0,09057 | +0,08511 |
| `bulk_density` | +0,10148 | +0,10725 |
| `yield_mean_prev` | +1,29232 | +1,30290 |
| `yield_prev_year` | +1,73173 | +1,62175 |
| `drainage_class_4` | +0,01531 | +0,05288 |
| `drainage_class_5` | −0,24648 | −0,22153 |
| `drainage_class_6` | +0,23117 | +0,16864 |
| **Terme constant (β₀)** | **8,67738** | **8,65297** |

Per a una variable numèrica, β és el canvi en t/ha que aporta una
desviació típica addicional d’aquella variable, amb la resta de
predictors fixos. L’historial regional té els coeficients numèrics
més grans en els dos ajustos. Amb α = 30, el pes de l’any anterior
baixa de 1,732 a 1,622. La penalització redueix la magnitud conjunta
dels coeficients (norma L2 de 2,213 a 2,125), mentre que alguns
coeficients individuals pugen perquè els pesos es reparteixen entre
variables relacionades.

### Ridge amb α = 10 sense tres columnes

Vam retirar `sos`, `eos` i l'indicador `drainage_class_4`
abans d'entrenar el Ridge. Això redueix l’ajust de **12 a 9
columnes**. Es mantenen els indicadors de drenatge de les classes
5 i 6. Per a la classe 4, tots dos valen zero, de manera que és la
categoria de referència. Vam mantenir les mateixes collites i la
mateixa preparació de dades.

| Període | Mostres | Ridge complet · RMSE (t/ha) | Ridge reduït · RMSE (t/ha) |
|---|---:|---:|---:|
| Validació interna 2009–2014 | 294 | 1,280 [1,092–1,463] | 1,278 [1,092–1,460] |
| Validació ampliada 2015–2018 | 187 | 1,194 [0,929–1,519] | 1,190 [0,930–1,511] |

Els intervals del 95 % provenen de 1.000 rèpliques de bootstrap
per anys complets. La diferència aparellada del model reduït
respecte al complet és de **−0,005 t/ha** [−0,009 a +0,006] en la
validació ampliada, amb **p = 0,50**. Amb quatre anys, no hi ha prou
evidència que eliminar les tres columnes millori la predicció.
L’ajust reduït conserva pràcticament el mateix error amb menys
columnes d’entrada.

### Ridge amb α = 10 sense `awc`

També vam treure `awc`, la capacitat del sòl de retenir aigua
disponible. Això deixa **8 columnes** després de codificar el
drenatge. Vam mantenir les mateixes particions i el mateix α.

| Període | Mostres | Ridge de 9 columnes amb `awc` · RMSE (t/ha) | Ridge de 8 columnes sense `awc` · RMSE (t/ha) |
|---|---:|---:|---:|
| Validació interna 2009–2014 | 294 | 1,278 [1,092–1,460] | 1,279 [1,085–1,466] |
| Validació ampliada 2015–2018 | 187 | 1,190 [0,930–1,511] | 1,193 [0,925–1,525] |

Els IC del 95 % provenen de 1.000 rèpliques de bootstrap per anys
complets. Sense `awc`, el RMSE puja **0,003 t/ha** en validació
ampliada (diferència aparellada [−0,008 a +0,013], **p = 0,875**).
Per als quatre anys observats, l’error es manté pràcticament igual
amb una columna menys.

## 19. Test del Ridge reduït amb `awc`

Hem escollit el **Ridge directe amb α = 10 i 9 columnes**. Es manté
`awc` i es retiren `sos`, `eos` i l’indicador de drenatge de
classe 4. Hem ajustat el model amb **719 mostres fins al 2018** i
l’hem avaluat en les mateixes **95 collites de 50 regions** que
el Lasso reentrenat.

| Període de test | Mostres | Ridge reduït · RMSE (t/ha) | Lasso directe · RMSE (t/ha) |
|---|---:|---:|---:|
| 2019 | 50 | 1,371 | 1,375 |
| 2020 | 45 | 1,227 | 1,235 |
| **2019–2020** | **95** | **1,305 [1,227–1,371]** | **1,311 [1,235–1,375]** |

Els claudàtors indiquen IC del 95 % amb 1.000 rèpliques de
bootstrap per anys complets. La diferència aparellada
Ridge menys Lasso és de **−0,006 t/ha** [−0,008 a −0,004],
amb **p = 0,50**. Amb dos anys, el bootstrap només remostreja
dos blocs i el contrast exacte té poca resolució. Els resultats
del test ja s’havien consultat en experiments anteriors, de
manera que aquest resultat és una comparació retrospectiva.

```powershell
python -B mapa_lasso.py --test --model ridge --entrena-fins 2018
```

### Per què l’RMSE passa d’1,190 a 1,305 t/ha?

| Ajust del Ridge reduït | Anys avaluats | RMSE i IC del 95 % (t/ha) |
|---|---|---:|
| Fins al 2014 | 2015–2018 | 1,190 [0,930–1,511] |
| Fins al 2014 | 2019–2020 | 1,310 [1,221–1,384] |
| Fins al 2018 | 2019–2020 | 1,305 [1,227–1,371] |

Quan mantenim fix l’ajust fins al 2014, canviar els anys avaluats
eleva l’RMSE en **0,120 t/ha**. Sobre les mateixes 95 collites
del test, reentrenar-lo fins al 2018 el redueix en **0,005 t/ha**
(diferència aparellada [−0,013 a +0,006]). La validació tenia tres
anys amb RMSE baix (0,924, 0,935 i 1,062 t/ha) i un any difícil
(2018, amb 1,659). Al test, els dos anys tenen errors superiors
als del 2015–2017. Aquest patró explica la diferència observada
entre blocs. Els dos anys de test són insuficients per establir
quina causa concreta va fer més difícils aquelles prediccions.

## 20. Ridge amb una variable de distància regional

Hem afegit una columna al Ridge reduït amb **α = 10** i `awc`.
Per a cada regió calculem `dist_km_mitjana_regions`, la mitjana
de les seves distàncies en quilòmetres a les altres 49 regions
del model. La columna resumeix com de cèntrica o perifèrica
és la regió. Les distàncies provenen de les coordenades del
CSV `location`, i el valor es manté igual per a tots els anys.
Aquest experiment afegeix un predictor fix, de manera que cada
regió conserva una predicció pròpia.

Els dos Ridge s’han entrenat i escalat amb les mateixes **532
mostres fins al 2014**, i s’han validat sobre les mateixes **187
collites de 50 regions** entre el 2015 i el 2018. El model de
referència té nou columnes i el de la distància, deu.

| Període | RMSE sense distància (t/ha) | RMSE amb distància (t/ha) |
|---|---:|---:|
| 2015 | 0,924 | 0,918 |
| 2016 | 0,935 | 0,941 |
| 2017 | 1,062 | 1,061 |
| 2018 | 1,659 | 1,635 |
| **2015–2018** | **1,190 [0,930–1,511]** | **1,181 [0,930–1,492]** |

Els intervals globals del 95 % provenen de 1.000 rèpliques de
bootstrap per anys complets. La diferència aparellada global
(amb distància menys sense distància) és de **−0,009 t/ha**
[−0,021 a +0,003], amb **p = 0,50**. La millora puntual més gran
es veu el 2018. Amb quatre anys, no hi ha prou evidència que la
distància mitjana millori la predicció. Les dades del 2019 i del
2020 no intervenen en aquesta comparació.

```powershell
python -B mapa_lasso.py --valida-distancies
```

## 21. Suavització amb el 20 % de les regions veïnes

Hem aplicat la regla al Ridge amb α = 10, `awc` i distància
mitjana, després de produir les seves prediccions. Dues regions
compten com a veïnes quan els seus polígons tenen un tram de
frontera compartit. El GeoJSON conté **111 parelles** que
compleixen aquest criteri.

La predicció ajustada és **0,8 × predicció pròpia + 0,2 × mitjana
de les prediccions dels veïns**. Tots els veïns amb predicció
tenen el mateix pes dins d’aquesta mitjana. Cada regió consulta
les prediccions originals del mateix any abans de fer cap
ajust. Això evita escampar els valors de manera iterativa o
utilitzar el rendiment real dels veïns. Les **9 de 187 collites**
sense cap veí disponible mantenen la predicció pròpia.

Per exemple, a **ES511 el 2016**, el Ridge prediu **5,944 t/ha**.
La mitjana dels seus tres veïns és de **9,645 t/ha**. La regla
80/20 li dona una predicció de **6,684 t/ha**.

| Any de validació | RMSE original (t/ha) | RMSE suavitzat (t/ha) |
|---|---:|---:|
| 2015 | 0,918 | 1,003 |
| 2016 | 0,941 | 1,164 |
| 2017 | 1,061 | 1,147 |
| 2018 | 1,635 | 1,691 |
| **2015–2018** | **1,181 [0,930–1,492]** | **1,284 [1,046–1,576]** |

Els intervals globals del 95 % provenen de 1.000 rèpliques de
bootstrap per anys complets. La diferència aparellada amb
suavització és de **+0,103 t/ha** [0,059–0,191]. L’error puja en
els quatre anys observats, i el contrast exacte dona **p = 0,125**,
el mínim bilateral possible amb quatre anys. La validació
observada afavoreix les prediccions originals. Amb aquesta mostra,
encara no podem generalitzar el resultat a altres temporades.

Per reproduir l’experiment, cal instal·lar Shapely al mateix
entorn de Python. El CSV opcional inclou la predicció original,
el nombre de veïns disponibles, la seva mitjana i el resultat
del 80/20 per a cada regió i any.

```powershell
python -m pip install shapely
python -B mapa_lasso.py --valida-veins --exporta-prediccions prediccions_veins.csv
```

### Comparació de pesos del veïnat

Vam repetir la combinació amb 17 percentatges de veïnat. Un pes
del 5 % significa conservar el 95 % de la predicció pròpia i
afegir el 5 % de la mitjana dels veïns amb frontera. Si no hi ha
cap veí amb predicció, es manté el 100 % del valor propi a tots
els percentatges. Vam mantenir fix l’ajust del Ridge i les mateixes
187 collites de validació del 2015–2018.

| Pes dels veïns | RMSE (t/ha) | IC del 95 % |
|---:|---:|---:|
| **0 %** | **1,181** | 0,930–1,492 |
| 1 % | 1,182 | 0,934–1,494 |
| 2,5 % | 1,186 | 0,941–1,496 |
| 5 % | 1,193 | 0,955–1,502 |
| 7,5 % | 1,203 | 0,962–1,510 |
| 10 % | 1,215 | 0,971–1,520 |
| 15 % | 1,245 | 1,001–1,544 |
| 20 % | 1,284 | 1,046–1,576 |
| 25 % | 1,331 | 1,099–1,613 |
| 30 % | 1,384 | 1,158–1,656 |
| 40 % | 1,508 | 1,294–1,759 |
| 50 % | 1,651 | 1,446–1,876 |
| 60 % | 1,808 | 1,610–2,009 |
| 70 % | 1,976 | 1,783–2,157 |
| 80 % | 2,153 | 1,963–2,315 |
| 90 % | 2,336 | 2,147–2,483 |
| 100 % | 2,524 | 2,335–2,657 |

Els intervals s’han calculat amb 1.000 rèpliques de bootstrap
per anys complets, fent servir els mateixos anys remostrejats
per a tots els pesos. L’RMSE observat puja a cada pas de la
graella. Al 1 % la diferència és de només **+0,002 t/ha**. Al
20 % arriba a **+0,103 t/ha**. Si escollim el pes segons aquest
criteri de validació, el millor valor provat és **0 %**.

### Mapes de la suavització, del 0 % al 100 %

El panell mostra les mateixes 49 regions amb predicció del **2016**
amb pesos de **0 %, 5 %, 20 %, 40 %, 60 % i 100 %**. Tots sis
mapes fan servir la mateixa escala en t/ha i mantenen en gris les
regions sense predicció. Al 0 % es veu la predicció pròpia del
Ridge. Al 100 %, cada regió rep la mitjana original dels seus
veïns, si en té cap amb predicció aquell any.

També hem atenuat el traç de la frontera per fer visible la
progressió. El color es manté uniforme dins de cada regió i
correspon a la predicció calculada per al percentatge del panell.
L’efecte visual es pot comparar amb la taula d’RMSE anterior.

![Sis mapes del Ridge el 2016, amb el pes dels veïns del 0 % al 100 %](mapes_suavitzacio_ridge_2016.png)

```powershell
python -B mapa_lasso.py --mapa-suavitzat --any 2016
```

## 22. Test i mapes del 2020 amb sis pesos

Mostrem sis pesos del veïnat sobre les **45 collites
del test del 2020**. El Ridge, amb **α = 10**, conserva `awc`
i el predictor de distància mitjana regional. S’ha ajustat
fins al 2018. El rendiment del 2019 pot entrar a l’historial
regional del 2020 i el rendiment real del 2020 es fa servir
per calcular l’error. Tots els percentatges combinen les mateixes
prediccions originals per les fronteres compartides.

| Pes dels veïns | RMSE al test del 2020 (t/ha) |
|---:|---:|
| **0 %** | **1,226** |
| 25 % | 1,398 |
| 50 % | 1,795 |
| 60 % | 1,990 |
| 80 % | 2,413 |
| 100 % | 2,865 |

El **0 %**, seleccionat a la validació, també dona el menor RMSE
observat al 2020. Amb un pes del 25 % l’error puja **0,172 t/ha**.
En els mapes, molts colors veïns s’aproximen a mesura que es dona
més pes a la mitjana. En aquest any, aquest canvi va acompanyat
d’una pujada de l’error. El 2020 és un sol any i, per tant, no
permet calcular un interval remostrejant anys complets.

Els mapes mantenen **una escala comuna** i pinten en gris les
14 regions sense predicció. Les fronteres es dibuixen amb menys
opacitat a mesura que augmenta el pes, mentre que el color de
cada polígon continua sent uniforme.

![Test del 2020. Sis mapes amb el 0 %, 25 %, 50 %, 60 %, 80 % i 100 % de pes dels veïns](mapes_suavitzacio_ridge_2020.png)

```powershell
python -B mapa_lasso.py --mapa-suavitzat --any 2020
```
