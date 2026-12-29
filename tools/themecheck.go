// Run from Wox/wox.core to exercise its actual theme parser and drawing validator.
package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"strings"

	"wox/common"
	_ "wox/ui/launcher"
	"wox/updater"
)

func check(err error) {
	if err != nil {
		panic(err)
	}
}

// Verify effective presentation independently of the sparse storage format.
func compare(before, after common.Theme, platform, variant string, caps ...string) {
	left, err := before.ResolveForTarget(platform, variant, caps...)
	check(err)
	right, err := after.ResolveForTarget(platform, variant, caps...)
	check(err)
	if !reflect.DeepEqual(left.ResolvedColors(), right.ResolvedColors()) {
		panic("resolved colors differ for " + platform + "/" + variant)
	}
	a, b := reflect.ValueOf(left), reflect.ValueOf(right)
	for i := 0; i < a.NumField(); i++ {
		field := a.Type().Field(i)
		if !field.IsExported() || field.Name == "SchemaVersion" || field.Name == "V3" || field.Name == "Windows" || field.Name == "MacOS" || field.Name == "Linux" || field.Name == "Surfaces" {
			continue
		}
		if !reflect.DeepEqual(a.Field(i).Interface(), b.Field(i).Interface()) {
			panic(fmt.Sprintf("%s/%s: %s differs", platform, variant, field.Name))
		}
	}
	// Ignore object ordering in raw drawing documents.
	normalize := func(s common.ThemeSurfaces) any {
		data, err := json.Marshal(s)
		check(err)
		var out any
		check(json.Unmarshal(data, &out))
		return out
	}
	if !reflect.DeepEqual(normalize(left.Surfaces), normalize(right.Surfaces)) {
		panic("surface mismatch")
	}
}

// Check the compact on-disk representation and all declared target branches.
func verifyV3(theme common.Theme) {
	theme.IsInstalled = true
	saved, err := json.Marshal(theme)
	check(err)
	restored, err := common.ParseThemeDocument(append(saved, '\n'), updater.CURRENT_VERSION)
	check(err)
	roundTrip, err := json.Marshal(restored)
	check(err)
	if !bytes.Equal(saved, roundTrip) {
		panic("authored v3 document changed after reload")
	}
	restored.AssetFiles = theme.AssetFiles
	check(restored.ValidateAssets())
	if restored.SchemaVersion != 3 || restored.V3 == nil || restored.ThemeId != theme.ThemeId {
		panic("theme identity or version changed")
	}
	var raw map[string]any
	check(json.Unmarshal(saved, &raw))
	for _, platform := range []string{"macos", "windows", "linux"} {
		compare(theme, restored, platform, "")
		branch, _ := raw[platform].(map[string]any)
		variants, _ := branch["variants"].(map[string]any)
		for variant := range variants {
			compare(theme, restored, platform, variant)
			compare(theme, restored, platform, variant, "backgroundBlur")
		}
	}
	fmt.Printf("validated v3 round trip %s %s\n", theme.ThemeName, theme.Version)
}

func main() {
	for _, path := range os.Args[1:] {
		fmt.Println(path)
		if strings.HasSuffix(path, ".wox-theme") {
			t, err := common.ReadThemePackage(path, updater.CURRENT_VERSION)
			check(err)
			if t.SchemaVersion == 3 {
				verifyV3(t)
			}
			fmt.Printf("validated package %s, schema %d\n", t.ThemeName, t.SchemaVersion)
			continue
		}
		data, err := os.ReadFile(path)
		check(err)
		var before common.Theme
		check(json.Unmarshal(data, &before))
		check(before.LoadThemeAssets(filepath.Dir(path)))
		if before.SchemaVersion == 3 {
			verifyV3(before)
			continue
		}
		out, err := common.ConvertThemeToV3(data)
		check(err)
		var after common.Theme
		check(json.Unmarshal(out, &after))
		check(after.LoadThemeAssets(filepath.Dir(path)))
		var raw map[string]any
		check(json.Unmarshal(data, &raw))
		count := 0
		for _, p := range []string{"macos", "windows", "linux"} {
			compare(before, after, p, "")
			count++
			branch, _ := raw[p].(map[string]any)
			variants, _ := branch["variants"].(map[string]any)
			for name := range variants {
				compare(before, after, p, name)
				compare(before, after, p, name, "backgroundBlur")
				count += 2
			}
		}
		output := filepath.Join(filepath.Dir(filepath.Dir(filepath.Dir(path))), "dist", "converted", filepath.Base(filepath.Dir(path)), "theme.json")
		check(os.MkdirAll(filepath.Dir(output), 0755))
		for name, contents := range before.AssetFiles {
			target := filepath.Join(filepath.Dir(output), filepath.FromSlash(name))
			check(os.MkdirAll(filepath.Dir(target), 0755))
			check(os.WriteFile(target, contents, 0644))
		}
		check(os.WriteFile(output, out, 0644))
		fmt.Printf("matched %d targets, wrote %s\n", count, output)
	}
}
