<?php
/**
 * Copiar a app/Console/Command/PlaywrightSeedShell.php
 *
 * Uso:
 *   ./Console/cake PlaywrightSeed
 *
 * create-playwright-users.php delega aquí si el archivo existe.
 * Adaptá el modelo, campos y roles a tu app.
 */
App::uses('AppShell', 'Console/Command');

class PlaywrightSeedShell extends AppShell {

	public function main() {
		$username = getenv('PORTAL_TEST_USER') ?: 'pw_user';
		$password = getenv('PORTAL_TEST_PASSWORD') ?: 'Playwright123!';

		$User = ClassRegistry::init('User');
		if (!$User) {
			$this->err('No se pudo cargar el modelo User. Adaptá PlaywrightSeedShell.');
			return 1;
		}

		$existing = $User->find('first', array(
			'conditions' => array('User.username' => $username),
			'recursive' => -1,
		));

		$data = array('User' => array(
			'username' => $username,
			'password' => $password,
			// 'email' => $username . '@example.invalid',
			// 'active' => 1,
		));

		if ($existing) {
			$User->id = $existing['User']['id'];
			if (!$User->save($data)) {
				$this->err('No se pudo actualizar el usuario e2e: ' . json_encode($User->validationErrors));
				return 1;
			}
			$this->out("Usuario e2e actualizado: {$username}");
		} else {
			$User->create();
			if (!$User->save($data)) {
				$this->err('No se pudo crear el usuario e2e: ' . json_encode($User->validationErrors));
				return 1;
			}
			$this->out("Usuario e2e creado: {$username}");
		}
		return 0;
	}
}
