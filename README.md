# cbor

CBOR, the binary format of RFC 8949, for Foundation programs that read and write it.

- `Parse` reads bytes that hold one value, and `ParseFirst` the value that they start with. An error
  tells at which byte it is. Values nest 200 deep at most.
- `Root`, `Field`, `FieldAt`, `Item`, `Each` and `EachField` walk the values. `FieldAt` finds a value
  under a number, as security keys use them. `Kind`, `Len`, `Tag` and `Content` describe them.
- `AsInteger`, `AsUnsigned`, `AsFloat`, `AsBool`, `AsBytes`, `AsText` and `AsSimple` return what a value
  holds, and `Raw` the bytes it is written with.
- `NewWriter` writes a value step by step: `StartMap`, `StartList`, `End`, `Integer`, `Text`, `Bytes`,
  `Float`, `Tag` and so on. No counts are needed.
- `Canonical` returns a value that was read in the deterministic form, for signatures.

What a writer returns is always in the deterministic form of RFC 8949: everything as short as it can
be, and maps in the order of their keys. A key that is there twice is an error, in reading and
writing.

## Use

```
dependency cbor ^0.1.0 registry foundation
```

```foundation
import cbor
import octets

fn reading(place String, degrees f64) Result<octets.Octets, String> {
    var out = cbor.NewWriter()
    out.StartMap()
    out.Text("place")
    out.Text(place)
    out.Text("degrees")
    out.Float(degrees)
    out.End()
    out.Finish()
}

fn placeOf(data octets.Octets) Option<String> {
    const document = cbor.Parse(data) else {
        return .None
    }
    const place = document.Field(document.Root(), "place") else {
        return .None
    }
    document.AsText(place)
}
```

The tests read the examples of appendix A of the RFC and 1497 random values that
[cbor2](https://github.com/agronholm/cbor2) wrote, and refuse the examples of appendix F that are not
well-formed. `gen/main.py` makes the values.

## License

MIT OR Apache-2.0.
