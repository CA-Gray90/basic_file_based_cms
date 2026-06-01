# from markdown import markdown

# print(markdown('# This is a heading!'))

# import os
# import yaml

# path = os.path.dirname(__file__)
# print(path)
# with open(f'{path}/cms/users.yaml') as file:
#     d = yaml.safe_load(file)

# print(d)

# import bcrypt

# password = b'secret'

# hashed = bcrypt.hashpw(password, bcrypt.gensalt())
# print(hashed)

# attempt = 'secret'
# attempt = attempt.encode()
# hashed = '$2b$12$jFmrnv/6rHlH8fqXLmxmXuLgayvdSfANjO.Lu.g4Pcw33TT3RM49u'
# hashed = hashed.encode()
# if bcrypt.hashpw(attempt, hashed) == hashed:
#     print('It matches')
# else:
#     print('Doesnt match')

# with the given list, get a list of files with appropriate version numbers or without if no version number

import re

# TEST 1
files = [
    'text.txt',
    'text_v1.txt',
    'file.txt',
    'text_v2.md',
    'text_1.txt',
    'text_v2.txt',
    'text_v1-2.txt',
    'textv2.txt',
    'text_vv2.txt',
    'text_v3.txt',
    'text_v40.txt',
    'text_v1_v2.txt'
    ]

given = 'text_v1.txt'

# TEST 2
# files = [
#     'text_v1.txt',
#     'file.txt',
#     'text_1.txt',
#     'text_v2.txt',
#     'text_v1-2.txt',
#     'textv2.txt',
#     'text_vv2.txt',
#     ]

# given = 'text.md'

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
    print(results)
    if len(results) > 1:
        latest_version = get_latest_version_number(results)
        print(latest_version)
        return f'{name}_v{latest_version + 1}.{ext}'
    return f'{name}_v2.{ext}'

result = get_next_version_name(files, given)
print(result)