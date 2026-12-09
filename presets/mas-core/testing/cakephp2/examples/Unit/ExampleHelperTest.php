<?php
/**
 * Copiar a app/Test/Case/Unit/ExampleHelperTest.php
 *
 * Test unitario puro: sin fixtures, sin $this->db.
 * El job unitarios falla si AllUnit existe pero no corre ningún caso.
 */
class ExampleHelperTest extends CakeTestCase {
	public function testTrimJoin() {
		$parts = array_map('trim', array('  hola ', 'mundo  '));
		$this->assertEquals('hola mundo', implode(' ', $parts));
	}
}
