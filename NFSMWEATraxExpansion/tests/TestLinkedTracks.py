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
        generated = self.mod / 'TrackMetadata/Tracks/A-directory-link/one/Song.wav.ini'
        self.assertEqual(Path(tracks[0]['metadata_path']), generated)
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
        metadata = self.mod / 'TrackMetadata/StreamerTracks/Folder/Music.wav.ini'
        self.assertEqual(Path(tracks[0]['metadata_path']), metadata)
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
