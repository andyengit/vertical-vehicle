#. Instala `l10n_ve_edi_tfhka_vehicle`.
#. En una factura TFHKA agrega una línea con un producto marcado como
   `Producto de vehículo`.
#. Asigna los seriales de chasis y las matrículas según `stock_lot_vehicle`.
#. Al generar el documento electrónico, cada serial se envía en
   `infoAdicionalItem` como `Seriales` con el formato
   `matrícula|serial de motor|serial de chasis`.
