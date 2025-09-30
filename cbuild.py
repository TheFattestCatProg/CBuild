#!/usr/bin/python3
############# CONFIGURATION #############
CACHE_DIR = '.buildcache/'
TARGET = 'demo/target/main.elf'

# Supports '*' and '**' in paths
C_FILES: list[str] = [
    'demo/**/*.c'
]
I_DIRS: list[str] = [
    'demo/inc'
]

CC = 'clang'
LD = 'clang'
ARCH_FLAGS: list[str] = [
    '-march=native'
]
C_FLAGS: list[str] = ARCH_FLAGS + [
    '-O2'
]
LD_FLAGS: list[str] = [

]

OBJ_COMPILE_FLAG = '-c'



########### BUILD SYSTEM CODE ###########
from os.path import join, dirname, exists, getmtime, normpath
from os import chdir, makedirs
from subprocess import run
from sys import stderr
from glob import glob
from tqdm import tqdm

def main():
    chdir(dirname(__file__))
    create_dir(CACHE_DIR)

    inc_flags = [f'-I{i}' for i in expand_asterisks(I_DIRS)]
    c_flags = C_FLAGS + inc_flags
    deps_dir = join(CACHE_DIR, 'deps')
    objs_dir = join(CACHE_DIR, 'objs')

    c_files = expand_asterisks(C_FILES)
    dep_jobs = get_deps_jobs(deps_dir, c_files)
    if dep_jobs:
        for job in tqdm(dep_jobs, desc='Dependencies'):
            tqdm.write(f'Updating dependencies for {job}')
            create_dep_file(deps_dir, job, c_flags)

    obj_jobs = get_objs_jobs(deps_dir, objs_dir, c_files)
    if obj_jobs:
        for job in tqdm(obj_jobs, desc='Compiling'):
            tqdm.write(f'Compiling {job}')
            create_obj_file(objs_dir, job, c_flags)

    if not exists(TARGET) or obj_jobs:
        print(f'Linking {TARGET}')
        link_target(objs_dir, c_files)


def get_deps_jobs(deps_dir: str, c_files: list[str]) -> list[str]:
    return [ i for i in c_files if need_update(depname(deps_dir, i), i)]


def get_objs_jobs(deps_dir: str, objs_dir: str, c_files: list[str]) -> list[str]:
    ret: list[str] = []
    for i in c_files:
        obj_file = objname(objs_dir, i)

        if not exists(obj_file):
            ret.append(i)
            continue

        with open(depname(deps_dir, i), 'r') as file:
            deps = [i.strip() for i in file.readlines()]

        if any(need_update(obj_file, j) for j in deps):
            ret.append(i)

    return ret


def create_dep_file(deps_dir: str, c_file: str, c_flags: list[str]):
    result = run([CC] + c_flags + ['-M', c_file], capture_output=True)
    if result.returncode != 0:
        _ = stderr.buffer.write(result.stderr)
        exit(1)

    output = result.stdout.decode()
    split_output = output.replace('\\', '').split()
    deps = split_output[1:]
    dep_file = depname(deps_dir, c_file)

    create_dir(dirname(dep_file))
    with open(dep_file, 'w') as file:
        _ = file.write('\n'.join(deps))

def create_obj_file(objs_dir: str, c_file: str, c_flags: list[str]):
    obj_name = objname(objs_dir, c_file)
    create_dir(dirname(obj_name))

    result = run([CC] + c_flags + [OBJ_COMPILE_FLAG, c_file, '-o', obj_name])

    if result.returncode != 0:
        exit(1)

def link_target(objs_dir: str, c_files: list[str]):
    create_dir(dirname(TARGET))

    result = run([LD] + LD_FLAGS + [objname(objs_dir, i) for i in c_files] + ['-o', TARGET])

    if result.returncode != 0:
        exit(1)


def depname(deps_dir: str, c_file: str):
    return join(deps_dir, c_file) + 'dep'

def objname(objs_dir: str, c_file: str):
    return join(objs_dir, c_file) + '.o'

def create_dir(path: str):
    if not exists(path):
        makedirs(path)

def need_update(dst: str, src: str):
    if not exists(dst): return True
    return getmtime(dst) < getmtime(src)

def expand_asterisks(paths: list[str]):
    return list({normpath(j) for i in paths for j in glob(i, recursive=True)})


if __name__ == '__main__': main()
