#!/bin/sh
set -eu
mkdir -p fuentes
curl -fLsS --retry 2 'https://datos.gob.cl/dataset/934b4b83-4fd4-476f-b8b4-ec5aa7e9157f/resource/5ae38a87-bf7f-43e8-9174-16668715296b/download/kpi_oferta_demanda.csv' -o 'fuentes/kpi_oferta_demanda.csv'
curl -fLsS --retry 2 'https://datos.gob.cl/dataset/934b4b83-4fd4-476f-b8b4-ec5aa7e9157f/resource/7a9c08ac-c36c-4b3f-b54a-e5a73536208e/download/trafico_historico.csv' -o 'fuentes/trafico_historico.csv'
curl -fLsS --retry 2 'https://datos.gob.cl/dataset/934b4b83-4fd4-476f-b8b4-ec5aa7e9157f/resource/23a54a1b-6234-4bfb-b45b-84fa147dc2ec/download/trafico.csv' -o 'fuentes/trafico.csv'
curl -fLsS --retry 2 'https://datos.gob.cl/dataset/d5fac3ed-01c7-43f0-9dc4-8970566bc059/resource/5bc8842e-d95a-4f8f-8ec6-acfbe700258a/download/bitacora-vuelos.parquet' -o 'fuentes/vuelos.parquet'
curl -fLsS --retry 2 'https://datos.gob.cl/dataset/7085b6e0-482a-403a-a569-6f6df4f30f82/resource/4d3c30d3-a7e1-40ef-9ec3-1af6a7b5164c/download/dim.aerolinea.csv' -o 'fuentes/dim.aerolinea.csv'
curl -fLsS --retry 2 'https://datos.gob.cl/dataset/7085b6e0-482a-403a-a569-6f6df4f30f82/resource/ca67dae0-8b11-49a5-b2d4-8cca5bc2ca4b/download/dim.actividad_dgac.csv' -o 'fuentes/dim.actividad_dgac.csv'
curl -fLsS --retry 2 'https://datos.gob.cl/dataset/7085b6e0-482a-403a-a569-6f6df4f30f82/resource/0663a4e0-c224-4ca9-98de-dfa7ec57bdbd/download/dim.aeropuerto.csv' -o 'fuentes/dim.aeropuerto.csv'
