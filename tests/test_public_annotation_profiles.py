"""Exercise the input contract without a model or network access."""

import importlib.util
import runpy
import tempfile
import unittest
import warnings
from pathlib import Path

from llm_spatial_omics_clustering.annotation.profiles import load_csv, load_h5ad


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "annotation"


class ClusterProfileCsvTests(unittest.TestCase):
    def test_example_preserves_cluster_strings_and_marker_order(self):
        profiles = load_csv(EXAMPLE / "cluster_profiles.csv")
        self.assertEqual(profiles.cluster_ids, ("007", "12", "04"))
        self.assertEqual(profiles.markers, ("Marker A", "Marker B", "Marker C"))
        self.assertEqual(profiles.means, ((4.0, 0.0, 1.0), (1.0, 5.0, 0.0), (0.0, 2.0, 6.0)))

    def test_invalid_headers_and_rows(self):
        invalid = [
            ("id,CD3\n1,2\n", "first CSV column"),
            ("cluster_id\n1\n", "nonempty, printable marker names"),
            ("cluster_id, ,CD3\n1,2,3\n", "nonempty, printable marker names"),
            ("cluster_id,CD3,CD3\n1,2,3\n", "unique marker names"),
            ("cluster_id,cluster_id\n1,2\n", "reserved"),
            ("cluster_id,CD3\n", "nonempty, printable cluster IDs"),
            ("cluster_id,CD3\n   ,2\n", "nonempty, printable cluster IDs"),
            ("cluster_id,CD3\n1,2\n1,3\n", "unique cluster IDs"),
            ("cluster_id,CD3\n1,not-a-number\n", "nonnumeric value"),
            ("cluster_id,CD3\n1,NaN\n", "nonfinite value"),
            ("cluster_id,CD3\n1,-inf\n", "nonfinite value"),
            ("cluster_id,CD3\n1,2,3\n", "wrong number of fields"),
            ('cluster_id,CD3\n"1,2\n', "Invalid CSV"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            for contents, message in invalid:
                with self.subTest(contents=contents):
                    path.write_text(contents, encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, message):
                        load_csv(path)


@unittest.skipUnless(importlib.util.find_spec("anndata"), "optional AnnData dependencies")
class ClusteredAnnDataTests(unittest.TestCase):
    def test_paired_example_reads_the_sparse_processed_layer(self):
        expected = load_csv(EXAMPLE / "cluster_profiles.csv")
        write_example = runpy.run_path(str(EXAMPLE / "make_example_h5ad.py"))["write_example"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "example.h5ad"
            write_example(path)
            self.assertEqual(load_h5ad(path, cluster_key="cluster", layer="processed"), expected)
            x = load_h5ad(path, cluster_key="cluster", layer="X")
            self.assertEqual(x.cluster_ids, expected.cluster_ids)
            self.assertEqual(x.markers, expected.markers)
            self.assertEqual(x.means, tuple(tuple(value + 10 for value in row) for row in expected.means))
            with self.assertRaisesRegex(ValueError, "column named"):
                load_h5ad(path, cluster_key="missing", layer="X")
            with self.assertRaisesRegex(ValueError, "measurement layer"):
                load_h5ad(path, cluster_key="cluster", layer="missing")

    def test_sparse_and_dense_x_support_implicit_zeros(self):
        import anndata
        import numpy as np
        import pandas as pd
        from scipy.sparse import csr_matrix

        matrix = np.array([[0.0, -1.0], [8.0, -2.0], [0.0, 5.0]])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "example.h5ad"
            for measurement in (matrix, csr_matrix(matrix)):
                with self.subTest(measurement=type(measurement).__name__):
                    data = anndata.AnnData(
                        X=measurement,
                        obs=pd.DataFrame({"group": ["010", "002", "010"]}, index=["a", "b", "c"]),
                        var=pd.DataFrame(index=["B", "A"]),
                    )
                    data.write_h5ad(path)
                    profiles = load_h5ad(path, cluster_key="group", layer=".X")
                    self.assertEqual(profiles.cluster_ids, ("010", "002"))
                    self.assertEqual(profiles.markers, ("B", "A"))
                    self.assertEqual(profiles.means, ((0.0, 2.0), (8.0, -2.0)))

    def test_rejects_invalid_measurements_clusters_or_markers(self):
        import anndata
        import numpy as np
        import pandas as pd

        invalid = [
            ([["a"], [None]], ["x"], [[0.0], [0.0]], "missing IDs"),
            ([[" "], ["b"]], ["x"], [[0.0], [0.0]], "nonempty, printable cluster IDs"),
            ([["a"], ["b"]], ["x", "x"], [[0.0, 1.0], [2.0, 3.0]], "unique marker names"),
            ([["a"], ["b"]], ["x"], [[0.0], [np.inf]], "nonfinite value"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "example.h5ad"
            for clusters, markers, measurements, message in invalid:
                with self.subTest(message=message):
                    obs = pd.DataFrame(clusters, index=["cell-1", "cell-2"], columns=["group"])
                    with warnings.catch_warnings():
                        warnings.filterwarnings("ignore", message="Variable names are not unique")
                        data = anndata.AnnData(
                            np.array(measurements), obs=obs, var=pd.DataFrame(index=markers)
                        )
                        data.write_h5ad(path)
                        with self.assertRaisesRegex(ValueError, message):
                            load_h5ad(path, cluster_key="group", layer="X")
