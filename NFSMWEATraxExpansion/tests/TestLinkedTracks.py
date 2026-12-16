"""Windows integration: the same Probe/catalog used by the native cache builder."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
import wave

PROJECT = Path(__file__).resolve().parents[1]
PROBE = Path(os.environ.get('EATRAX_PROBE', PROJECT / 'bin/Release/NFSMWEATraxProbe.exe'))
sys.path.insert(0, str(PROJECT / 'runtime'))
from track_metadata import prepare_sidecars


def junction(path, target):
    subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/J', str(path), str(target)],
                   check=True, capture_output=True)


def shortcut(path, target, arguments=''):
    # Save format with Windows' own Shell Link writer; never execute the link.
    env = {**os.environ, 'EATRAX_FIXTURE_LINK': str(path),
           'EATRAX_FIXTURE_TARGET': str(target), 'EATRAX_FIXTURE_ARGUMENTS': arguments}
    script = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:EATRAX_FIXTURE_LINK);"
              "$s.TargetPath=$env:EATRAX_FIXTURE_TARGET;"
              "if($env:EATRAX_FIXTURE_ARGUMENTS){$s.Arguments=$env:EATRAX_FIXTURE_ARGUMENTS};"
              "$s.Save()")
    subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
                   env=env, check=True, capture_output=True, timeout=15)


def song(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as stream:
        stream.setparams((2, 2, 44100, 0, 'NONE', 'not compressed'))
        stream.writeframes(bytes(44100 * 2))
    return path


@unittest.skipUnless(os.name == 'nt', 'requires the Windows Win32 probe and NTFS links')
class LinkedTracksTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='eatrax-linked-tracks-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.mod = self.root / 'mod'
        self.tracks = self.mod / 'Tracks'
        self.tracks.mkdir(parents=True)
        self.external = self.root / 'library'
        self.external.mkdir()

    def run_probe(self, *args):
        result = subprocess.run([str(PROBE), *map(str, args)],
                                check=True, capture_output=True, timeout=15)
        return result.stdout.decode('utf-8')

    def catalog(self, mode=0):
        return json.loads(self.run_probe('--export-native-jobs', self.mod, mode))

    def assert_paths(self, tracks, expected, root=None):
        root = root or self.tracks
        self.assertEqual([Path(t['path']).relative_to(root).as_posix() for t in tracks],
                         expected)

    def test_directory_alias_junction_cycle_and_metadata(self):
        first = song(self.external / 'one' / 'Song.wav')
        second = song(self.external / 'two' / 'Song.wav')
        direct = song(self.tracks / 'Native.wav')
        saved = second.with_suffix('.ini')
        saved.write_text('[Track]\nTitle=Library override\nMode=FE\n', encoding='ascii')
        untouched = {p: p.read_bytes() for p in (first, second, saved)}
        junction(self.tracks / 'B-duplicate-junction', self.external)
        (self.tracks / 'A-directory-link').symlink_to(self.external, target_is_directory=True)
        junction(self.external / 'back-to-tracks', self.tracks)
        (self.tracks / 'Broken-directory-link').symlink_to(self.root / 'absent', target_is_directory=True)
        junction(self.tracks / 'Z-here', self.tracks)
        tracks = self.catalog()
        self.assert_paths(tracks, ['A-directory-link/one/Song.wav', 'A-directory-link/two/Song.wav',
                                   'Native.wav'])
        self.assertEqual(tracks, self.catalog())
        generated = Path(tracks[0]['metadata_path'])
        self.assertEqual(generated.parent, self.mod / 'TrackMetadata/Generated/Tracks')
        self.assertFalse(tracks[1]['generate_metadata'])
        self.assertEqual(Path(tracks[2]['metadata_path']), direct.with_suffix('.ini'))
        prepare_sidecars(self.mod, tracks)
        self.assertTrue(generated.is_file())
        self.assertTrue(direct.with_suffix('.ini').is_file())
        self.assertFalse(first.with_suffix('.ini').exists())
        self.assertEqual({p: p.read_bytes() for p in untouched}, untouched)
        self.assertIn('mode=1 title=Library override', self.run_probe('--catalog', self.mod))
        override = self.mod / 'TrackMetadata/Tracks/A-directory-link/two/Song.wav.ini'
        override.parent.mkdir(parents=True, exist_ok=True)
        override.write_text('[Track]\nTitle=Local override\nMode=IG\n', encoding='ascii')
        self.assertIn('mode=2 title=Local override', self.run_probe('--catalog', self.mod))

    def test_junction_root_and_streamer_mode(self):
        source = song(self.external / 'Folder' / 'Music.wav')
        streamer = self.mod / 'StreamerTracks'
        junction(streamer, self.external)
        self.assertEqual(self.catalog(), [])
        tracks = self.catalog(1)
        self.assert_paths(tracks, ['Folder/Music.wav'], root=streamer)
        metadata = Path(tracks[0]['metadata_path'])
        self.assertEqual(metadata.parent, self.mod / 'TrackMetadata/Generated/StreamerTracks')
        prepare_sidecars(self.mod, tracks)
        self.assertTrue(metadata.is_file())
        self.assertFalse(source.with_suffix('.ini').exists())

    def test_individual_file_link_duplicate_prefers_direct(self):
        direct = song(self.tracks / 'z-Direct.wav')
        (self.tracks / 'a-Duplicate.wav').symlink_to(direct)
        outside = song(self.external / 'Source.wav')
        (self.tracks / 'b-Link.wav').symlink_to(outside)
        junction(self.tracks / 'c-Folder', self.external)
        (self.tracks / 'Broken.wav').symlink_to(self.root / 'absent.wav')
        tracks = self.catalog()
        self.assert_paths(tracks, ['b-Link.wav', 'z-Direct.wav'])
        self.assertEqual(Path(tracks[0]['metadata_path']), self.tracks / 'b-Link.ini')
        prepare_sidecars(self.mod, tracks)
        self.assertTrue((self.tracks / 'b-Link.ini').is_file())
        self.assertFalse(outside.with_suffix('.ini').exists())

    def test_metadata_destination_cannot_follow_junction(self):
        source = song(self.external / 'Music.wav')
        junction(self.tracks / 'Library', self.external)
        outside = self.root / 'metadata-write-trap'
        outside.mkdir()
        junction(self.mod / 'TrackMetadata', outside)
        tracks = self.catalog()
        self.assert_paths(tracks, ['Library/Music.wav'])
        messages = []
        prepare_sidecars(self.mod, tracks, messages.append)
        self.assertTrue(any('metadata destination contains a directory link' in m for m in messages))
        self.assertFalse(source.with_suffix('.ini').exists())
        self.assertEqual(list(outside.iterdir()), [])

    def test_windows_shortcuts_with_local_file_and_directory_targets(self):
        album = self.external / 'Album'
        first = song(album / '001.wav')
        single = song(self.external / '曲.wav')
        shortcut(self.tracks / 'A-Album.lnk', album)
        shortcut(self.tracks / 'B-File.lnk', single)
        shortcut(self.tracks / 'Z-Duplicate.lnk', album)
        shortcut(album / 'Cycle.lnk', self.tracks)
        tracks = self.catalog()
        self.assertEqual([Path(t['path']) for t in tracks], [first, single])
        self.assertEqual(tracks, self.catalog())
        prepare_sidecars(self.mod, tracks)
        original_meta = Path(tracks[1]['metadata_path'])
        self.assertTrue(original_meta.is_file())
        self.assertFalse(first.with_suffix('.ini').exists())
        self.assertFalse(single.with_suffix('.ini').exists())
        second = song(album / '002.wav')
        new_target = song(self.external / 'Replacement.wav')
        shortcut(self.tracks / 'B-File.lnk', new_target)
        tracks = self.catalog()
        self.assertEqual([Path(t['path']) for t in tracks], [first, second, new_target])
        self.assertNotEqual(Path(tracks[2]['metadata_path']), original_meta)
        prepare_sidecars(self.mod, tracks)
        self.assertIn('title=Replacement', self.run_probe('--catalog', self.mod))
        second.unlink()
        self.assertEqual([Path(t['path']) for t in self.catalog()], [first, new_target])
        self.assertFalse(new_target.with_suffix('.ini').exists())
        self.assertFalse(any(album.glob('*.ini')))

    def test_shortcuts_refuse_arguments_invalid_or_unsupported_targets(self):
        playable = song(self.tracks / 'Valid.wav')
        args_target = song(self.external / 'WithArgs.wav')
        shortcut(self.tracks / 'Arguments.lnk', args_target, '--fixture')
        dead = song(self.external / 'Gone.wav')
        shortcut(self.tracks / 'Missing.lnk', dead)
        dead.unlink()
        other = self.external / 'Unsupported.txt'
        other.write_text('not a song', encoding='ascii')
        shortcut(self.tracks / 'Unsupported.lnk', other)
        (self.tracks / 'Bad.lnk').write_bytes(b'invalid')
        (self.tracks / 'Website.url').write_text('[InternetShortcut]\nURL=https://example.invalid/')
        self.assertEqual([Path(t['path']) for t in self.catalog()], [playable])

    def test_inaccessible_branch_does_not_hide_other_tracks(self):
        denied = self.external / 'inaccessible'
        song(denied / 'Hidden.wav')
        junction(self.tracks / 'A-Restricted', denied)
        song(self.tracks / 'B-Playable.wav')
        account = subprocess.check_output(['whoami.exe'], text=True).strip()
        # Deny list-directory to this account, then remove only the test ACL.
        subprocess.run(['icacls.exe', str(denied), '/deny', f'{account}:(RD)'],
                       check=True, capture_output=True)
        self.addCleanup(subprocess.run, ['icacls.exe', str(denied), '/remove:d', account],
                        check=True, capture_output=True)
        self.assert_paths(self.catalog(), ['B-Playable.wav'])


if __name__ == '__main__':
    unittest.main()
