"""Pruebas contra un remoto temporal sin red y sin datos privados."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import publicar_sellados as pub


def sample(count, minute=10):
    rows = ''.join(f'| {name} | {count} | ... |\n' for name in pub.corte.MODELS)
    return (f'Corte del 26/12/2026 a las 17:{minute} UTC. **{count} partidos finalizados**.\n'
            + rows + rows)


class PublicationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.remote = (self.root / 'remote.git').as_posix()
        self.work = self.root / 'work'
        self.work.mkdir()
        self.git('init', '--bare', self.remote)
        self.git('init', '-b', 'x5-especialistas')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Prueba')
        self.git('config', 'commit.gpgsign', 'false')
        self.git('remote', 'add', 'origin', self.remote)
        self.table = self.work / pub.TABLE
        self.table.parent.mkdir(parents=True)
        self.table.write_text(sample(5), encoding='utf8')
        self.git('add', pub.TABLE)
        self.git('commit', '-m', 'base')
        self.git('push', 'origin', 'HEAD:' + pub.REF)
        self.before = self.git('rev-parse', 'HEAD')

    def git(self, *args):
        return pub.git(*args, cwd=self.work)

    def current(self):
        return self.git('ls-remote', 'origin', pub.REF).split()[0]

    def run_publish(self, text, dry=False):
        return pub.publish(text, dry=dry, cwd=self.work, url=self.remote)

    def test_clock_dry_and_regression(self):
        self.assertIn('Sin cambios', self.run_publish(sample(5, 12)))
        self.assertIn('Ensayo', self.run_publish(sample(6), True))
        with self.assertRaises(ValueError):
            self.run_publish(sample(4))
        self.assertEqual(self.current(), self.before)

    def test_only_table_even_with_staged_private_file_and_local_commit(self):
        private = self.work / 'local.txt'
        private.write_text('ejemplo')
        self.git('add', 'local.txt')
        self.git('commit', '-m', 'cambio local')
        self.table.write_text('edición local', encoding='utf8')
        self.git('add', pub.TABLE)
        local = self.git('rev-parse', 'HEAD')
        index = self.git('write-tree')
        self.run_publish(sample(8))
        remote = self.current()
        self.assertEqual(self.before, self.git('rev-parse', remote + '^'))
        self.assertEqual(self.git('ls-tree', '-r', '--name-only', remote), pub.TABLE)
        self.assertEqual(self.git('show', remote + ':' + pub.TABLE), sample(8).strip())
        self.assertEqual(self.git('rev-parse', 'HEAD'), local)
        self.assertEqual(self.git('write-tree'), index)
        self.assertEqual(self.table.read_text(encoding='utf8'), 'edición local')

    def test_clean_checkout_and_repeat(self):
        self.run_publish(sample(6))
        after = self.current()
        self.assertNotEqual(after, self.before)
        self.assertEqual(after, self.git('rev-parse', 'HEAD'))
        self.assertEqual(self.git('status', '--porcelain'), '')
        self.run_publish(sample(6, 11))
        self.assertEqual(after, self.current())

    def test_race_does_not_overwrite_newer_commit(self):
        make = pub.candidate
        def competing(parent, text, cwd):
            self.git('push', 'origin', make(parent, sample(9), cwd) + ':' + pub.REF)
            return make(parent, text, cwd)
        with patch.object(pub, 'candidate', competing), self.assertRaises(RuntimeError):
            self.run_publish(sample(6))
        self.assertEqual(self.git('show', self.current() + ':' + pub.TABLE), sample(9).strip())
