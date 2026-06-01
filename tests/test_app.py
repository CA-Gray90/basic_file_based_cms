import bcrypt, unittest, os, shutil
from app import app
import yaml

class AppTest(unittest.TestCase):
    def admin_login(self):
        with self.client as c:
            with c.session_transaction() as sess:
                sess['user'] = {'name' : 'admin'}
            return c

    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()

        # Set up file paths to tests directory
        self.root = os.path.abspath(os.path.dirname(__file__))
        self.data_dir = os.path.join(os.path.dirname(__file__), 'data')
        
        # Set up directory and files
        os.makedirs(self.data_dir, exist_ok=True)
        self.create_document("about.md", "#Python is...")
        self.create_document("changes.txt", "This is the changes file.")
        self.file_names = [os.path.basename(path) for path in os.listdir(self.data_dir)]

        # Set up credentials
        users = {'admin' : bcrypt.hashpw(b'secret', bcrypt.gensalt()),
                'charles' : bcrypt.hashpw(b'password', bcrypt.gensalt())}

        with open(os.path.join(self.root, 'users.yaml'), 'w') as file:
            yaml.safe_dump(users, file)
        
        self.users = users

    def tearDown(self):
        shutil.rmtree(self.data_dir, ignore_errors=True)

    def create_document(self, name, content=""):
        with open(os.path.join(self.data_dir, name), 'w') as file:
            file.write(content)
    
    # @unittest.skip
    def test_index(self):
        with self.client.get('/') as response:
            self.assertEqual(response.status_code, 200)
            for file in self.file_names:
                self.assertIn(file, response.get_data(as_text=True))
    
    # @unittest.skip
    def test_viewing_text_document_not_signed_in(self):
        with self.client.get('/changes.txt') as response:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content_type, "text/plain; charset=utf-8")
            self.assertIn("This is the changes file.",
                          response.get_data(as_text=True))

    # @unittest.skip
    def test_non_existent_file(self):
        with self.client.get('/non_existent_document.txt') as response:
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.headers['location'], '/')
        
        with self.client.get(f'{response.headers['location']}') as response:
            self.assertIn(
                'non_existent_document.txt does not exist.',
                response.get_data(as_text=True))

        with self.client.get('/') as response:
            self.assertNotIn(
                'non_existent_document.txt',
                response.get_data(as_text=True))

    # @unittest.skip        
    def test_markdown_renders_properly(self):
        with self.client.get('/about.md') as response:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content_type, 'text/html; charset=utf-8')
            self.assertIn('<h1>Python is...</h1>', response.get_data(as_text=True))
    
    # @unittest.skip
    def test_edit_page_not_signed_in(self):
        with self.client.get('/changes.txt/edit') as response:
            self.assertEqual(response.status_code, 302)
        
        with self.client.get(response.headers['Location']) as follow_response:
            self.assertIn('You must be signed in to do that.', follow_response.get_data(as_text=True))

    # @unittest.skip
    def test_edit_page_signed_in(self):
        self.admin_login()
        with self.client.get('/changes.txt/edit') as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn('Edit content of changes.txt:',
                          response.get_data(as_text=True))

    # @unittest.skip
    def test_save_document_signed_in(self):
        self.admin_login()
        contents = 'Some changes.'
        with self.client.post(
            '/changes.txt/save',
            data={'new_contents' : contents}
            ) as response:

            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.location, '/')
        
        with self.client.get(response.location) as follow_response:
            self.assertIn('changes.txt has been updated',
                          follow_response.get_data(as_text=True))
        
        with self.client.get('/changes.txt') as response:
            self.assertEqual(response.get_data(as_text=True), contents)
    
    # @unittest.skip
    def test_new_document_page_signed_out(self):
        with self.client.get('/new') as response:
            self.assertEqual(response.status_code, 302)

        with self.client.get(response.headers['Location']) as follow_response:
            self.assertIn('You must be signed in to do that.', follow_response.get_data(as_text=True)) 

    # @unittest.skip
    def test_new_document_page_signed_in(self):
        self.admin_login()
        with self.client.get('/new') as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn('<input', response.get_data(as_text=True))
            self.assertIn('<button', response.get_data(as_text=True))
    
    # @unittest.skip
    def test_create_new_document(self):
        self.admin_login()
        with self.client.post(
            '/new/save',
            data={'new_document' : 'New_file.txt'}
                ) as response:

            self.assertEqual(response.location, '/')

        with self.client.get(response.location) as follow_response:
            file_list = os.listdir(self.data_dir)
            self.assertIn('New_file.txt', file_list)
            self.assertIn('New_file.txt has been created.',
                          follow_response.get_data(as_text=True))

    # @unittest.skip
    def test_create_new_doc_without_name(self):
        self.admin_login()
        with self.client.post('/new/save',
                              data={"new_document" : ""},
                              follow_redirects=True) as response:
            self.assertIn('A name is required.', response.get_data(as_text=True))

    # @unittest.skip
    def test_delete_document_not_signed_in(self):
        with self.client.post('/changes.txt/delete') as response:
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.location, '/users/signin')
    
    # @unittest.skip
    def test_delete_document(self):
        self.admin_login()
        self.create_document("Test.txt")
        self.assertIn("Test.txt", os.listdir(self.data_dir))

        with self.client.get('/') as response:
            self.assertIn("Test.txt", response.get_data(as_text=True))
            self.assertIn("Delete", response.get_data(as_text=True))
        
        with self.client.post('/Test.txt/delete') as response:
            self.assertEqual(response.status_code, 302)
        
        with self.client.get(response.location) as follow_response:
            self.assertIn('Test.txt has been deleted.', follow_response.get_data(as_text=True))
            self.assertNotIn('Test.txt', os.listdir(self.data_dir))
    
    # @unittest.skip
    def test_delete_non_existent_document(self):
        self.admin_login()
        with self.client.post('/Example.txt/delete') as response:
            self.assertEqual(response.location, '/')
        
        with self.client.get('/') as follow_response:
            self.assertIn('Example.txt does not exist.', follow_response.get_data(as_text=True))
    
    # @unittest.skip
    def test_sign_in(self):
        with self.client.get('/') as response:
            self.assertIn('Sign In', response.get_data(as_text=True))

        with self.client.get('/users/signin') as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn('Password:', response.get_data(as_text=True))
        
        with self.client.post('/users/validate',
                              data={'username' : 'admin',
                                    'password' : 'secret'},
                                    follow_redirects=True) as response:
            self.assertIn('Welcome admin!', response.get_data(as_text=True))
            self.assertIn('You are signed in as admin', response.get_data(as_text=True))

    # @unittest.skip
    def test_incorrect_sign_in(self):
        with self.client.post('/users/validate',
                              data={'username' : 'someone',
                                    'password' : 'password'}) as response:
            self.assertIn('Invalid Credentials.', response.get_data(as_text=True))

    # @unittest.skip
    def test_sign_out(self):
        with self.client.post('/users/validate',
                              data={'username' : 'admin',
                                    'password' : 'secret'},
                                    follow_redirects=True) as response:
            self.assertIn('Sign out', response.get_data(as_text=True))

        with self.client.post('/users/signout', follow_redirects=True) as response:
            self.assertIn('You have been signed out.', response.get_data(as_text=True))

    # @unittest.skip        
    def test_edit_with_signin(self):
        self.admin_login()
        response = self.client.get('/changes.txt/edit')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Edit content of changes.txt', response.get_data(as_text=True))

    # @unittest.skip
    def test_sign_in_as_other_user(self):
        with self.client.post('/users/validate',
                              data={'username' : 'charles',
                                    'password' : 'password'},
                                    follow_redirects=True) as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn('Welcome charles!', response.get_data(as_text=True))
    
    # @unittest.skip
    def test_valid_file_extensions(self):
        self.admin_login()
        accepted = ['.txt', '.md']
        extensions = ['.py', '.txt', '.md', '.docx', '.fake']

        for extension in extensions:
            response = self.client.post(
                '/new/save',
                data = {
                    'new_document' : f'test{extension}'
                }
            )

            if extension not in accepted:
                self.assertEqual(response.status_code, 422)
                self.assertIn("That&#39;s not an accepted file extension.",
                            response.get_data(as_text=True))
            else:
                self.assertEqual(response.status_code, 302)
                follow_response = self.client.get(response.location)
                self.assertEqual(follow_response.status_code, 200)

                response_data = follow_response.get_data(as_text=True)
                self.assertIn(f'test{extension} has been created',
                                response_data)
                self.assertIn(f'test{extension}', response_data)
    
    # @unittest.skip
    def test_no_file_extension_default(self):
        self.admin_login()
        response = self.client.post(
            '/new/save',
            data = {
                'new_document' : 'test'
            })
        
        self.assertEqual(response.status_code, 302)
        follow_response = self.client.get(response.location)
        response_data = follow_response.get_data(as_text=True)
        self.assertIn('test.txt has been created.', response_data)
        self.assertIn('test.txt', response_data)

    # @unittest.skip
    def test_valid_file_name(self):
        self.admin_login()
        invalid_test_names = ['invalid#$name.sda', '@#!.txt', 'hello.world.txt']
        for name in invalid_test_names:
            response = self.client.post(
                '/new/save',
                data = {
                    'new_document' : f'{name}'
                }
            )

            self.assertIn(
                'Valid file name characters are alphanumeric, underscores and hyphens only.',
                response.get_data(as_text=True)
            )

    # @unittest.skip
    def test_empty_file_name(self):
        self.admin_login()
        response = self.client.post(
            '/new/save',
            data = {
                'new_document' : ''
            })
        
        self.assertEqual(response.status_code, 422)
        self.assertIn('A name is required.', response.get_data(as_text=True))

    # @unittest.skip
    def test_name_already_exists(self):
        self.create_document('test.txt')
        self.admin_login()
        response = self.client.post(
            '/new/save',
            data = {'new_document' : 'test.txt'}
        )

        self.assertEqual(response.status_code, 422)
        self.assertIn('That name already exists', response.get_data(as_text=True))

    # @unittest.skip
    def test_duplicate_button(self):
        self.create_document('new_file.txt', 'Contents')
        self.admin_login()
        response = self.client.post(
            '/new_file.txt/duplicate'
        )

        self.assertEqual(response.status_code, 302)
        follow_response = self.client.get(response.location)
        self.assertEqual(follow_response.status_code, 200)
        self.assertIn('new_file_v2.txt', follow_response.get_data(as_text=True))
        
        
        with self.client.get('/new_file_v2.txt') as response:
            self.assertIn('Contents', response.get_data(as_text=True))

        with self.client.post(
            '/new_file.txt/duplicate',
            follow_redirects=True) as response_2:
            self.assertEqual(response.status_code, 200)
            self.assertIn('new_file_v3.txt', response_2.get_data(as_text=True))

    # @unittest.skip
    def test_sign_up_page(self):
        with self.client.get('/users/new') as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn('Welcome to the sign up page.', response.get_data(as_text=True))

    # @unittest.skip
    def test_sign_new_user(self):
        with self.client.post(
            '/users/new/sign_up',
            data = {
                'new_user' : 'User1',
                'new_password' : 'password'
            },
            follow_redirects=True) as response:

            self.assertEqual(response.status_code, 200)
            self.assertIn('New account has been created.',
                          response.get_data(as_text=True))
        
        with self.client.post(
            '/users/validate',
            data = {
                'username' : 'User1',
                'password' : 'password'
            },
            follow_redirects=True) as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn('Welcome User1!', response.get_data(as_text=True))

    # @unittest.skip
    def test_invalid_user_sign_ups(self):
        with self.client.post(
            '/users/new/sign_up',
            data = {
                'new_user' : '',
                'new_password' : ''
            }
        ) as response:
            self.assertEqual(response.status_code, 422)
            self.assertIn('Username or password cannot be empty.',
                          response.get_data(as_text=True))
        
        with self.client.post(
            '/users/new/sign_up',
            data = {
                'new_user' : 'New#user',
                'new_password' : 'password!'
            }
        ) as response:
            self.assertEqual(response.status_code, 422)
        
        with self.client.post(
            '/users/new/sign_up',
            data = {
                'new_user' : 'admin',
                'new_password' : 'new_password'
            }
        ) as response:
            self.assertEqual(response.status_code, 422)
            self.assertIn('That username already exists',
                          response.get_data(as_text=True))