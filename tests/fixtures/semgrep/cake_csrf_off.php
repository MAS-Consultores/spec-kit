<?php
// K2 fixture: every way a controller turns off CakePHP 2 CSRF / tamper protection.
// Each line tagged "expect: <rule>" must be reported by mas-security-cake.yml.
class BenchDeleteController extends AppController {
    public $components = array('Security' => array('csrfCheck' => false, 'validatePost' => false)); // expect: mas-cake-security-check-disabled

    public function beforeFilter() {
        parent::beforeFilter();
        $this->Security->csrfCheck = false; // expect: mas-cake-security-check-disabled
        $this->Security->validatePost = false; // expect: mas-cake-security-check-disabled
        $this->Security->unlockedActions = array('delete'); // expect: mas-cake-unlocked-actions
        $this->Security->unlockedActions[] = 'edit'; // expect: mas-cake-unlocked-actions
        $this->Components->unload('Security'); // expect: mas-cake-security-component-unloaded
    }
}
