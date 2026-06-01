import re

def get_versions(files, file_name, ext):
    '''Filters the list to get all the versions of the given clean file name and extension.'''

    return [file for file in files 
            if re.match(f'{file_name}(_v\d+)?\.{ext}', file)]

def get_latest_version_number(files):
    '''Given a list of valid file versions, returns the latest version as an integer.'''

    def key_function(name):
        name = name.split('.')[0]
        results = []
        for d in name[::-1]:
            if d.isdigit():
                results.append(d)
            else:
                break
        results.reverse()

        if results:
            return int(''.join(results))
        return 0

    versions = map(key_function, files)
    return max(versions)

def get_next_version_name(files, given):
    '''Returns name of next version of given file.
    Versions have _v(num) added to the name.
    If there are no new versions, next version is {file_name}_v2.{ext}'''

    name, ext = given.split('.')
    results = get_versions(files, name, ext)
    if len(results) > 1:
        latest_version = get_latest_version_number(results)
        return f'{name}_v{latest_version + 1}.{ext}'
    return f'{name}_v2.{ext}'

def valid_filename_characters(file_name):
    if file_name.count('.') > 1:
       return False 
    return all(char.isalnum() or char in ['.', '_', '-']
               for char in file_name)

def has_extension(file_name):
    return '.' in file_name

def valid_extension(file_name):
    if has_extension(file_name):
        return file_name.endswith('.txt') or file_name.endswith('.md')
    return True

def valid_username(username):
    '''Valid usernames are alphanumeric with '_' only.'''

    return all(c.isalnum() or c == '_' for c in username)