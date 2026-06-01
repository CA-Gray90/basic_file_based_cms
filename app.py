import bcrypt
from flask import (
    flash,
    Flask,
    g,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)

from functools import wraps
from markdown import markdown
import os
from utils import (
    get_next_version_name,
    has_extension,
    valid_filename_characters,
    valid_extension,
    valid_username
)
import yaml

app = Flask(__name__)
app.secret_key = 'secret_1'


def user_signed_in():
    if session['user']:
        return True
    return False

def requires_login(route):
    @wraps(route)
    def wrapper(*args, **kwargs):
        if not user_signed_in():
            flash('You must be signed in to do that.')
            return redirect(url_for('sign_in'))
        return route(*args, **kwargs)
    return wrapper

def get_data_path():
    if app.config['TESTING']:
        return os.path.join(os.path.dirname(__file__), 'tests', 'data')
    else:
        return os.path.join(os.path.dirname(__file__), 'cms', 'data')

def load_user_credentials():
    filename = 'users.yaml'
    if app.config['TESTING']:
        path = os.path.join(os.path.dirname(__file__), 'tests', filename)
    else:
        path = os.path.join(os.path.dirname(__file__), 'cms', filename)

    with open(path, 'r') as file:
        return yaml.safe_load(file)

def save_new_credentials(name, password):
    filename = 'users.yaml'
    if app.config['TESTING']:
        path = os.path.join(os.path.dirname(__file__), 'tests', filename)
    else:
        path = os.path.join(os.path.dirname(__file__), 'cms', filename)

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    data = {name : hashed}
    existing_users = load_user_credentials()
    existing_users.update(data)
    with open(path, 'w') as file:
        yaml.safe_dump(existing_users, file)
    
def validate_password(attempt, hashed):
    attempt = attempt.encode()
    if type(hashed) == str:
        hashed = hashed.encode()
    return bcrypt.hashpw(attempt, hashed) == hashed

@app.before_request
def get_filepaths():
    g.root_path = os.path.abspath(os.path.dirname(__file__))
    g.data_dir_path = get_data_path()
    g.files = sorted([os.path.basename(path) for path in os.listdir(g.data_dir_path)])

@app.before_request
def set_session_user_default():
    session.setdefault('user', None)

def is_markdown(file_name):
    path = g.data_dir_path + '/' + file_name
    return os.path.splitext(path)[1] == '.md'

@app.route('/')
def home():
    return render_template('index.html', files=g.files, user=session['user'])

@app.route('/<file_name>')
def display(file_name):
    if file_name not in g.files:
        flash(f'{file_name} does not exist.')
        return redirect(url_for('home')) # Argument for url_for must be the view function name

    if is_markdown(file_name):
        with open(f'{g.data_dir_path}/{file_name}', 'r') as file:
            content = file.read()
            return render_template('markdown.html',
                                   contents=markdown(content),
                                   file_name=file_name)

    return send_from_directory(g.data_dir_path, f'{file_name}')

@app.route('/<file_name>/edit')
@requires_login
def edit_document(file_name):
    if file_name not in g.files:
        flash(f'{file_name} does not exist.')
        return redirect(url_for('home'))

    with open(f'{g.data_dir_path}/{file_name}', 'r') as file:
        contents = file.read()
    return render_template('edit_document.html', file_name=file_name, contents=contents)

@app.route('/<file_name>/save', methods=['POST'])
@requires_login
def save_document(file_name):
    new_contents = request.form['new_contents']
    with open(f'{g.data_dir_path}/{file_name}', 'w') as file:
        file.write(new_contents)

    flash(f'{file_name} has been updated.')
    return redirect(url_for('home'))

@app.route('/new')
@requires_login
def new_document():
    return render_template('new.html')

@app.route('/new/save', methods=['POST'])
@requires_login
def save_new():
    file_name = request.form['new_document'].strip()
    if not file_name:
        flash('A name is required.')
        return render_template('new.html'), 422
    elif not valid_filename_characters(file_name):
        flash("Valid file name characters are alphanumeric, underscores and hyphens only.")
        return render_template('new.html', file_name=file_name), 422
    elif file_name in g.files:
        flash('That name already exists.')
        return render_template('new.html', file_name=file_name), 422
    elif not valid_extension(file_name):
        flash("That's not an accepted file extension.")
        return render_template('new.html', file_name=file_name), 422
    else:
        if not has_extension(file_name):
            file_name += '.txt'
        with open(f'{g.data_dir_path}/{file_name}', 'w') as file:
            file.write("")
        
        flash(f'{file_name} has been created.')
        return redirect(url_for('home'))

@app.route('/<file_name>/delete', methods=['POST'])
@requires_login
def delete_file(file_name):
    if file_name in g.files:
        os.remove(f'{g.data_dir_path}/{file_name}')
        flash(f'{file_name} has been deleted.')
    else:
        flash(f'{file_name} does not exist.')
    return redirect(url_for('home'))

@app.route('/users/signin')
def sign_in():
    user = ''
    if request.args:
        user = request.args.get('username')
    return render_template('sign_in.html', user=user)

@app.route('/users/validate', methods=['POST'])
def validate_credentials():
    users = load_user_credentials()
    user, password = request.form['username'], request.form['password']
    if user in users.keys() and validate_password(password, users[user]):
        session['user'] = {'name' : user}
        flash(f'Welcome {user}!')
        return redirect(url_for('home')) # redirect needs a URL

    flash('Invalid Credentials.')
    return render_template('sign_in.html', user=user), 422

@app.route('/users/signout', methods=['POST'])
def sign_out():
    session['user'] = None
    flash('You have been signed out.')
    return redirect(url_for('home'))

@app.route('/<file_name>/duplicate', methods=['POST'])
@requires_login
def duplicate_file(file_name):
    duplicate_file_name = get_next_version_name(g.files, file_name)
    with open(f'{g.data_dir_path}/{file_name}', 'r') as file:
        contents = file.read()
    
    with open(f'{g.data_dir_path}/{duplicate_file_name}', 'w') as file:
        file.write(contents)

    flash(f'{file_name} has been duplicated.')
    return redirect(url_for('home'))

@app.route('/users/new')
def sign_up():
    return render_template('sign_up.html')

@app.route('/users/new/sign_up', methods=['POST'])
def save_new_user():
    new_user = request.form['new_user'].strip()
    password = request.form['new_password']

    if (not new_user) or (not password):
        flash('Username or password cannot be empty.')
        return render_template('sign_up.html'), 422
    
    existing_users = load_user_credentials()
    if new_user in existing_users.keys():
        flash('That username already exists, please choose another.')
        return render_template('sign_up.html'), 422
    
    if not valid_username(new_user):
        flash('Username can contain alphabetic or numeric characters with underscores only.')
        return render_template('sign_up.html'), 422

    save_new_credentials(new_user, password)
    flash('New account has been created.')
    return redirect(url_for('sign_in', username=new_user))

if __name__ == '__main__':
    app.run(debug=True, port=5003)