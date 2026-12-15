import unittest

from synax.diagnostics import analyze_sx, analyze_sx_json, render_rustc_style


class TestSynaxRustGradeDiagnostics(unittest.TestCase):
    def test_multi_diagnostics_div_zero_and_typo_with_quick_fixes(self):
        src = (
            "kernel ecg_filter(x: tensor<f32>) -> f32 {\n"
            "  let unused_var = 1.0;\n"
            "  let v = meann(x) / 0.0;\n"
            "  return v;\n"
            "}\n"
        )
        diags = analyze_sx(src, filename="ecg.sx", strict=True)
        codes = {d.code for d in diags}
        self.assertIn("E0201", codes)
        self.assertIn("E0312", codes)
        self.assertIn("W0001", codes)
        self.assertIn("W0002", codes)

        typo = next(d for d in diags if d.code == "E0201")
        self.assertIn("mean", typo.help)
        self.assertTrue(typo.fixes and typo.fixes[0].replacement == "mean")

        rendered = render_rustc_style(src, diags, filename="ecg.sx")
        self.assertIn("--> ecg.sx:", rendered)
        self.assertIn("^^^^^", rendered)
        self.assertIn("= help:", rendered)

    def test_unbalanced_delimiter_detected(self):
        src = "kernel bad(x: f32) -> f32 {\n  return x;\n"
        diags = analyze_sx(src, filename="bad.sx")
        self.assertTrue(any(d.code == "E0104" for d in diags))

    def test_json_output_clean_kernel(self):
        src = (
            "kernel ok(x: tensor<f32>) -> f32 {\n"
            "  safety { nonfinite = heal(0.0); }\n"
            "  return sum(x);\n"
            "}\n"
        )
        raw = analyze_sx_json(src, filename="ok.sx", strict=False)
        self.assertIn('"ok": true', raw.lower())


if __name__ == "__main__":
    unittest.main()
