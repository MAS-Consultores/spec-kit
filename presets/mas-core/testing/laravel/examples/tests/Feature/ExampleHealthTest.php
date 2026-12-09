<?php

namespace Tests\Feature;

use Tests\TestCase;

/**
 * Ejemplo de Feature test. Copiá a tests/Feature/ del proyecto.
 * Ajustá la ruta: Laravel 11+ suele exponer /up; apps viejas usan /.
 */
class ExampleHealthTest extends TestCase
{
    public function test_application_responds(): void
    {
        $response = $this->get('/up');
        if ($response->status() === 404) {
            $response = $this->get('/');
        }
        $response->assertSuccessful();
    }
}
