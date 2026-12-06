import os
import sys
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ['JWT_SECRET'] = 'isolated-refactor-test-secret-only'

import jwt
from app import create_app
from app import db
from app.services import recipe_service


class RecipeChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app('testing')
        self.app.config['DATABASE'] = str(Path(self.temp.name) / 'test.db')
        self.client = self.app.test_client()
        with self.app.app_context():
            db.init_db()
            db.init_db()
            connection = db.get_db()
            self.assertEqual(connection.execute('PRAGMA foreign_keys').fetchone()[0], 1)
            connection.executemany(
                'INSERT INTO users (id, username, email, password_hash, role) VALUES (?, ?, ?, ?, ?)',
                [(1, 'owner', 'owner@example.test', 'hash', 'user'),
                 (2, 'other', 'other@example.test', 'hash', 'user'),
                 (3, 'admin', 'admin@example.test', 'hash', 'admin')],
            )
            connection.commit()

    def tearDown(self):
        self.temp.cleanup()

    def headers(self, user=1, role='user', expired=False):
        token = jwt.encode({'sub': str(user), 'role': role,
                            'exp': datetime.now(timezone.utc) + timedelta(minutes=-1 if expired else 10)},
                           os.environ['JWT_SECRET'], algorithm='HS256')
        return {'Authorization': f'Bearer {token}'}

    def create(self, title='Toast', **extras):
        return self.client.post('/recipes', headers=self.headers(),
                                json={'title': title, 'ingredients': 'bread', **extras})

    def test_create_validation_defaults_conflict_and_service(self):
        self.assertEqual(self.client.post('/recipes', json={}).status_code, 401)
        response = self.client.post('/recipes', headers=self.headers(), json={})
        self.assertEqual((response.json, response.status_code),
                         ({'error': 'title and ingredients are required'}, 400))
        response = self.create()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json, {'id': 1, 'title': 'Toast', 'ingredients': 'bread',
                                         'instructions': '', 'is_public': True})
        self.assertEqual(self.create().status_code, 409)
        self.assertEqual(self.create('Soup').status_code, 201)
        with self.app.app_context():
            body, status = recipe_service.create_recipe(1, {'title': 'Rice', 'ingredients': 'rice'})
            self.assertEqual(status, 201)
            self.assertIsInstance(body, dict)

    def test_reads_private_auth_and_existing_list_behavior(self):
        public = self.create().json['id']
        private = self.create('Secret', is_public=False).json['id']
        self.assertEqual(self.client.get(f'/recipes/{public}', headers={'Authorization': 'bad'}).status_code, 200)
        self.assertEqual(len(self.client.get('/recipes').json), 2)
        self.assertEqual(self.client.get('/recipes/999').status_code, 404)
        self.assertEqual(self.client.get(f'/recipes/{private}').status_code, 401)
        self.assertEqual(self.client.get(f'/recipes/{private}', headers=self.headers()).status_code, 200)
        for user, role in [(2, 'user'), (3, 'admin')]:
            self.assertEqual(self.client.get(f'/recipes/{private}', headers=self.headers(user, role)).status_code, 403)
        response = self.client.get(f'/recipes/{private}', headers=self.headers(expired=True))
        self.assertEqual((response.json, response.status_code), ({'error': 'token has expired'}, 401))
        self.assertEqual(self.client.get(f'/recipes/{private}', headers={'Authorization': 'Bearer invalid'}).status_code, 401)

    def test_update_validation_permissions_conflicts(self):
        self.create()
        self.create('Soup')
        url = '/recipes/1'
        self.assertEqual(self.client.patch(url, json={'title': 'New'}).status_code, 401)
        self.assertEqual(self.client.patch(url, headers=self.headers(2), json={}).status_code, 403)
        self.assertEqual(self.client.patch('/recipes/999', headers=self.headers(), json={}).status_code, 404)
        self.assertEqual(self.client.patch(url, headers=self.headers(), json={}).status_code, 400)
        self.assertEqual(self.client.patch(url, headers=self.headers(), json={'unknown': 1}).status_code, 400)
        self.assertEqual(self.client.patch(url, headers=self.headers(), json={'title': 'Soup'}).status_code, 409)
        response = self.client.patch(url, headers=self.headers(), json={'ingredients': 'whole wheat', 'is_public': False})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json['is_public'])
        self.assertEqual(response.json['ingredients'], 'whole wheat')
        self.assertEqual(self.client.patch(url, headers=self.headers(3, 'admin'), json={'title': 'New'}).status_code, 200)

    def test_delete_owner_admin_and_missing(self):
        self.create()
        self.create('Soup')
        self.assertEqual(self.client.delete('/recipes/1').status_code, 401)
        self.assertEqual(self.client.delete('/recipes/1', headers=self.headers(2)).status_code, 403)
        response = self.client.delete('/recipes/1', headers=self.headers())
        self.assertEqual((response.status_code, response.data), (204, b''))
        self.assertEqual(self.client.delete('/recipes/1', headers=self.headers()).status_code, 404)
        self.assertEqual(self.client.delete('/recipes/2', headers=self.headers(3, 'admin')).status_code, 204)

    def test_registration_login_still_work(self):
        data = {'username': 'new', 'email': 'new@example.test', 'password': 'test-password'}
        self.assertEqual(self.client.post('/register', json=data).status_code, 201)
        self.assertEqual(self.client.post('/register', json=data).status_code, 409)
        self.assertEqual(self.client.post('/login', json={'username': 'new', 'password': 'wrong'}).status_code, 401)
        response = self.client.post('/login', json={'username': 'new', 'password': 'test-password'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('token', response.json)


if __name__ == '__main__':
    unittest.main(verbosity=2)
