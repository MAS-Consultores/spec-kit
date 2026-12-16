<?php
/**
 * Ejemplo de test UNITARIO aislado (sin Moodle, sin BD).
 *
 * Reglas:
 *  - Nombre de archivo *_test.php; una clase por archivo con el mismo nombre.
 *  - Solo probar funciones/clases PHP puras (formateo, parseo, reglas de negocio sin $DB).
 *  - Si necesitas $DB, generadores o $CFG real → va en Behat (tests/behat) o Playwright (e2e/).
 *
 * Reemplaza project_tests_require() por tu helper real y borra la función de ejemplo.
 */
require_once dirname(__DIR__) . '/bootstrap.php';

project_tests_require('local/miplugin/lib_helpers.php');

if (!function_exists('project_example_slugify')) {
    /** Helper de ejemplo para que la plantilla ejecute algo. Bórralo al traer el tuyo. */
    function project_example_slugify(string $text): string {
        $text = strtolower(trim($text));
        $text = preg_replace('/[^a-z0-9]+/', '-', $text) ?? '';
        return trim($text, '-');
    }
}

final class example_helper_test extends advanced_testcase {
    public function test_slugify_normalises_text(): void {
        $this->assertSame('curso-de-prueba', project_example_slugify('  Curso de Prueba '));
        $this->assertSame('a-b', project_example_slugify('A___B'));
        $this->assertSame('', project_example_slugify('***'));
    }

    // PHPUnit 10 a 12 (Moodle 5.x): data providers por atributo, no por anotación @dataProvider.
    #[\PHPUnit\Framework\Attributes\DataProvider('slug_provider')]
    public function test_slugify_with_provider(string $input, string $expected): void {
        $this->assertSame($expected, project_example_slugify($input));
    }

    public static function slug_provider(): array {
        return [
            'simple' => ['Hola', 'hola'],
            'numbers' => ['Modulo 2', 'modulo-2'],
        ];
    }
}
