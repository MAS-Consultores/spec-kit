<?php

namespace Tests\Unit;

use PHPUnit\Framework\TestCase;

/**
 * Ejemplo de test unitario puro (sin HTTP ni DB).
 * Copiá a tests/Unit/ del proyecto y reemplazá por lógica real.
 */
class ExampleHelperTest extends TestCase
{
    public function test_trim_and_join(): void
    {
        $parts = array_map('trim', ['  hola ', 'mundo  ']);
        $this->assertSame('hola mundo', implode(' ', $parts));
    }
}
