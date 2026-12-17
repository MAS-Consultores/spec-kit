<?php
// Plantilla mínima de plugin local_* con las tres capas de tests.
// Copia la carpeta a public/local/<tunombre>/ y renombra "ejemplo" en todos los archivos.
defined('MOODLE_INTERNAL') || die();

$plugin->component = 'local_ejemplo';
$plugin->version   = 2026100500;
$plugin->requires  = 2025041400; // Moodle 5.0
$plugin->maturity  = MATURITY_ALPHA;
$plugin->release   = '0.1.0';
