Stock Lot Vehicle
==================

El serial de chasis es el nombre del lote. Si el producto es de vehículo, el serial de motor es obligatorio al crear o elegir el lote. La matrícula es otro lote. Un producto de vehículo puede configurar su producto de matrícula para agregarlo automáticamente al pedido de venta y facturación.

Use Cases / Context
-------------------

El serial de chasis ya es el nombre del lote. El motor se anota en el mismo lote y la matrícula se gestiona como un lote propio. El producto de vehículo puede configurar su producto de matrícula para agregar automáticamente la línea de matrícula en el pedido de venta, sincronizada con la cantidad.

Usage
-----

#. En el producto marca Producto de vehículo. El producto debe tener seguimiento por lote o serie.
#. Si el producto de vehículo lleva matrícula, configura el Producto de matrícula.
#. Al crear o elegir el serial, completa Serial de motor. Es obligatorio.
#. El nombre del lote es el serial de chasis.
#. Crea el lote de la matrícula con un producto que no sea de vehículo. Su nombre es el número de matrícula.
#. En Matrícula elige ese lote.
#. La factura impresa muestra una tabla con serial de chasis, serial de motor y matrícula.
#. Al agregar un vehículo a un pedido de venta se agrega automáticamente la línea de su producto de matrícula con la misma cantidad.
#. Al facturar el pedido, la línea de matrícula queda asociada con la línea del vehículo y su asignación en la factura.
#. En Asignar matrículas solo se muestran las matrículas despachadas en la entrega del pedido.

Credits
-------

Authors
~~~~~~~

* andyengit

Contributors
~~~~~~~~~~~~

* andyengit <anderson.armeya@gmail.com>
