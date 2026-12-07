using TMPro;
using UnityEngine;
using UnityEngine.TextCore;

// The four arrow keys as one inline glyph for the instruction texts and the controls bar: the usual inverted T (up over left, down, right), two rows of small keys no taller than a key chip, drawn
// into a texture at runtime and served to TextMeshPro as a sprite (`[Arrows]` in a text becomes `<sprite name="arrows">`, UiStyle.Chips). Every TextMeshPro text the interface builds gets this
// sprite asset (UiStyle.Apply). The keys use the chip's own look (a white wash, white arrows), so it sits among the other chips.
public static class ArrowGlyph
{
    public const string Name = "arrows";
    public const string Tag = "<sprite name=\"arrows\">";

    // `[Ring]` in a text: the harvest ring of the crosshair on a bush (the same radii and colour as AimCrosshair's ring, full), about as tall as a key chip.
    public static string RingTag => $"<color=#{ColorUtility.ToHtmlStringRGB(AimCrosshair.RingColor)}><sprite name=\"circle\" tint=1></color>";

    private const int Key = 64;              // a key's width and height in the texture, pixels
    private const int Gap = 6;
    private const int Pad = 2;
    private const float Radius = 11f;
    private const float ChipHeight = 1.5f;         // a key chip is about this many font sizes tall (the text's line plus the chip's padding); the glyph is as tall
    private static TMP_SpriteAsset _asset;

    public static TMP_SpriteAsset Asset => _asset != null ? _asset : (_asset = Build());

    private static TMP_SpriteAsset Build()
    {
        int w = Pad * 2 + Key * 3 + Gap * 2, h = Pad * 2 + Key * 2 + Gap;
        int arrowsWidth = w;
        w += Gap + Key;                                  // the circle's cell, to the right of the keys
        var texture = new Texture2D(w, h, TextureFormat.RGBA32, false) { name = "ArrowKeysGlyph", filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
        var pixels = new Color32[w * h];
        // (column, row from the top, arrow direction): up over the middle, left, down and right below
        DrawKey(pixels, w, h, 1, 0, 0f, 1f);
        DrawKey(pixels, w, h, 0, 1, -1f, 0f);
        DrawKey(pixels, w, h, 1, 1, 0f, -1f);
        DrawKey(pixels, w, h, 2, 1, 1f, 0f);
        float circleX = arrowsWidth + Gap + Key / 2f, circleY = h / 2f;
        for (int y = 0; y < h; y++)
        {
            for (int x = arrowsWidth + Gap; x < w; x++)
            {
                float r = new Vector2(x + 0.5f - circleX, y + 0.5f - circleY).magnitude / (Key * 0.5f);       // as a fraction of the half size, like the ring sprite's own
                float alpha = Mathf.Min(Coverage((r - AimCrosshair.RingOuter) * Key * 0.5f), Coverage((AimCrosshair.RingInner - r) * Key * 0.5f));
                if (alpha > 0f)
                {
                    pixels[y * w + x] = new Color32(255, 255, 255, (byte)Mathf.RoundToInt(alpha * 255f));
                }
            }
        }

        texture.SetPixels32(pixels);
        texture.Apply(false, true);

        TMP_SpriteAsset asset = ScriptableObject.CreateInstance<TMP_SpriteAsset>();
        asset.name = "ArrowKeys";
        asset.hideFlags = HideFlags.HideAndDontSave;
        asset.spriteSheet = texture;
        Material source = TMP_Settings.defaultSpriteAsset != null ? TMP_Settings.defaultSpriteAsset.material : null;
        asset.material = source != null ? new Material(source) : new Material(Shader.Find("TextMeshPro/Sprite"));
        asset.material.mainTexture = texture;
        asset.spriteInfoList = new System.Collections.Generic.List<TMP_Sprite>();      // a legacy table, empty: without it the first lookup tries to upgrade the asset and fails
        asset.UpdateLookupTables();
        // The glyph is as tall as a key chip (ChipHeight font sizes), its top where a chip's top is (0.72 of its height above the baseline).
        var glyph = new TMP_SpriteGlyph(0, new GlyphMetrics(arrowsWidth, h, 0f, h * 0.72f, arrowsWidth), new GlyphRect(0, 0, arrowsWidth, h), 1f, 0);
        asset.spriteGlyphTable.Add(glyph);
        var character = new TMP_SpriteCharacter(0xFFFE, glyph) { name = Name, scale = 1f };
        asset.spriteCharacterTable.Add(character);
        // the circle: centred on the chip's middle (0.22 of the chip height above the baseline)
        var circleGlyph = new TMP_SpriteGlyph(1, new GlyphMetrics(Key, Key, 0f, h * 0.22f + Key / 2f, Key + 8f), new GlyphRect(arrowsWidth + Gap, (int)(circleY - Key / 2f), Key, Key), 1f, 0);
        asset.spriteGlyphTable.Add(circleGlyph);
        asset.spriteCharacterTable.Add(new TMP_SpriteCharacter(0xFFFE, circleGlyph) { name = "circle", scale = 1f });
        asset.faceInfo = new FaceInfo { pointSize = h / ChipHeight, scale = 1f, ascentLine = h * 0.72f, descentLine = -h * 0.28f, lineHeight = h, baseline = 0f };
        asset.UpdateLookupTables();
        return asset;
    }

    private static void DrawKey(Color32[] pixels, int w, int h, int column, int row, float dx, float dy)
    {
        float x0 = Pad + column * (Key + Gap), yTop = h - Pad - row * (Key + Gap), y0 = yTop - Key;       // the texture's y grows upwards
        float cx = x0 + Key / 2f, cy = y0 + Key / 2f;
        for (int y = Mathf.Max(0, (int)y0 - 1); y < Mathf.Min(h, (int)yTop + 2); y++)
        {
            for (int x = Mathf.Max(0, (int)x0 - 1); x < Mathf.Min(w, (int)(x0 + Key) + 2); x++)
            {
                float px = x + 0.5f - cx, py = y + 0.5f - cy;
                float body = Coverage(RoundedBox(px, py, Key / 2f, Key / 2f, Radius));
                float arrow = Coverage(Triangle(px, py, dx, dy, 26f));
                float alpha = Mathf.Max(0.33f * body, arrow * body);         // the key a white wash like the chips, the arrow solid white on it
                if (alpha > 0f)
                {
                    pixels[y * w + x] = new Color32(255, 255, 255, (byte)Mathf.RoundToInt(alpha * 255f));
                }
            }
        }
    }

    private static float Coverage(float signedDistance) => Mathf.Clamp01(0.5f - signedDistance);       // 0 outside, 1 inside, one pixel of smoothing

    private static float RoundedBox(float x, float y, float halfW, float halfH, float radius)
    {
        float qx = Mathf.Abs(x) - (halfW - radius), qy = Mathf.Abs(y) - (halfH - radius);
        return new Vector2(Mathf.Max(qx, 0f), Mathf.Max(qy, 0f)).magnitude + Mathf.Min(Mathf.Max(qx, qy), 0f) - radius;
    }

    // An isosceles triangle pointing along (dx, dy), `size` long from its tip to the middle of its base and as wide as it is long.
    private static float Triangle(float x, float y, float dx, float dy, float size)
    {
        float along = x * dx + y * dy, across = x * -dy + y * dx;           // along the direction, and across it
        float a = along + size * 0.5f;                                      // 0 at the base, `size` at the tip
        float half = (size - a) * 0.5f;                                     // the half-width left at this distance from the base
        float sideDistance = (half - Mathf.Abs(across)) * 0.894f;           // the slope of the sides is 1:2
        return -Mathf.Min(a, sideDistance);
    }
}
