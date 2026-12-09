<?php
// K2 fixture: normal SecurityComponent use; mas-security-cake.yml reports nothing here.
class BookingsController extends AppController {
    public $components = array('Security' => array('csrfExpires' => '+1 hour'), 'Paginator');

    public function beforeFilter() {
        parent::beforeFilter();
        $this->Security->blackHoleCallback = 'blackhole';
        $this->Security->requirePost('delete');
    }

    public function delete($id = null) {
        $this->request->allowMethod('post');
    }
}
