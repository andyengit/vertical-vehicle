Venezuela TFHKA EDI Vehicle Serials
===================================

En las líneas de vehículos de una factura TFHKA se agrega el nodo
`infoAdicionalItem` con un registro `Seriales` por cada serial del vehículo.
El valor separa matrícula, serial de motor y serial de chasis con `|`.

Use Cases / Context
-------------------

Cada vehículo se identifica por el lote del chasis, el serial de motor del
lote y el lote de la matrícula asignado en la línea o en el lote.

Usage
-----

#. Instala `l10n_ve_edi_tfhka_vehicle`.
#. En una factura TFHKA agrega una línea con un producto marcado como
   `Producto de vehículo`.
#. Asigna los seriales de chasis y las matrículas según `stock_lot_vehicle`.
#. Al generar el documento electrónico, cada serial se envía en
   `infoAdicionalItem` como `Seriales` con el formato
   `matrícula|serial de motor|serial de chasis`.

Credits
-------

Authors
~~~~~~~

* andyengit

Contributors
~~~~~~~~~~~~

* andyengit <anderson.armeya@gmail.com>
