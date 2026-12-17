# Are We Fast Yet in Fly

These programs are ports to Fly of the benchmarks of
[Are We Fast Yet](https://github.com/smarr/are-we-fast-yet) (Stefan Marr, Benoit Daloze, Hanspeter
Mössenböck, "Cross-Language Compiler Benchmarking: Are We Fast Yet?", DLS 2016), from its Java version. The
sources there come from several places, each under its own license, which these ports keep:

- Bounce, List, Permute, Queens, Sieve, Storage, Towers, CD, Havlak, Json and the support library: the SOM
  benchmarks and Are We Fast Yet, MIT license, Copyright (c) Stefan Marr and the other authors named in each
  Java file.
- Mandelbrot and NBody: The Computer Language Benchmarks Game, revised BSD license, Copyright (c) Isaac Gouy
  and the contributors named in each Java file.
- Richards and DeltaBlue: Mario Wolczko's versions, under the license that comes with them.

Where Fly differs from Java the port says so at the top of the file:

- no downcast: Richards hands each task its data through a closure;
- no array of anything: Storage keeps its arrays in nodes;
- no comparison of two values of a type parameter: the sets and the dictionary of Havlak are written for
  what they hold, the red-black tree of CD takes its order as a function, and `Vector.remove` asks which
  element to take out;
- a constructor cannot hand `this` to another object: a DeltaBlue constraint joins its planner right after
  `new`;
- the small vectors of CD are structs, values as in Fly's own code;
- the document of Json is built once from pieces of text ([`jsonData.fly`](jsonData.fly));
- every object is deleted, since Fly has no garbage collector.
