# Mapa de campings: cómo está hecho

Para verlo en tu compu, dejá todos los archivos en la misma carpeta y hacé doble clic en `index.html`. Necesita internet.

El fondo cambia según dónde la abras. Con doble clic en tu compu usa OpenFreeMap, que tiene calles y los datos de OpenStreetMap. Publicada en un sitio web usa el mapa clásico de OpenStreetMap. Si ninguno carga, queda un dibujo simple.

## Qué hace cada archivo

- **campings.js** es la lista de campings, como una planilla escrita en texto. Es el único que vas a tocar por ahora.
- **index.html** es la página: arma el mapa, la lista y las fichas leyendo `campings.js`.
- **lugares.js** tiene los campings sin revisar, las estaciones de servicio y los lugares con wifi, traídos de OpenStreetMap. Lo genera un programa, `herramientas/importar.py`: no lo edites a mano, porque se reemplaza entero.
- **mapa.js** tiene el dibujo simple de la provincia. No hace falta abrirlo.

## Cómo agregar un camping

1. Abrí `campings.js` con el Bloc de notas (Windows) o TextEdit (Mac).
2. Copiá un bloque entero, desde `{` hasta `},`.
3. Pegalo al final, justo antes de `];`.
4. Cambiá los datos. Los textos van entre comillas y los números sin puntos: `27500`.
5. Si no sabés algo, poné `null`. La página va a decir "Sin confirmar".
6. Guardá y volvé a cargar la página. Tiene que aparecer una carpa nueva.

**La ubicación:** en openstreetmap.org hacé clic derecho sobre el lugar y elegí "Mostrar dirección". El primer número es `lat` y el segundo es `lon`. Los dos llevan signo menos.

**Una foto:** guardala en la misma carpeta y poné su nombre: `foto: "lobos.jpg"`. Usá fotos tuyas o con permiso.

Si después de guardar no aparece nada, casi siempre falta una coma o una comilla. Deshacé el último cambio y probá de nuevo.
