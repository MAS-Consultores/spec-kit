<?php
/**
 * Copiar a app/Test/Case/AllUnitTest.php
 *
 * Convención: tests sin fixtures ni DB viven en Test/Case/Unit/
 * El job "unitarios" corre: ./Console/cake test app AllUnit
 */
class AllUnitTest extends CakeTestSuite {
	public static function suite() {
		$suite = new CakeTestSuite('Unitarios (sin DB)');
		$dir = TESTS . 'Case' . DS . 'Unit';
		if (is_dir($dir)) {
			$suite->addTestDirectoryRecursive($dir);
		}
		return $suite;
	}
}
