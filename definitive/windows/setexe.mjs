// Иконка и сведения о версии в AIProtocolTrilogy.exe (без Windows и wine)
import * as ResEdit from 'resedit';
import fs from 'fs';
const [exe, ico, ver] = process.argv.slice(2);
const data = fs.readFileSync(exe);
const pe = ResEdit.NtExecutable.from(data, { ignoreCert: true });
const res = ResEdit.NtExecutableResource.from(pe);
const icon = ResEdit.Data.IconFile.from(fs.readFileSync(ico));
for (const g of ResEdit.Resource.IconGroupEntry.fromEntries(res.entries)) {
  ResEdit.Resource.IconGroupEntry.replaceIconsForResource(res.entries, g.id, g.lang, icon.icons.map((i) => i.data));
}
const vi = ResEdit.Resource.VersionInfo.fromEntries(res.entries)[0];
const [a, b, c] = ver.split('.').map(Number);
vi.setFileVersion(a, b, c, 0, 1033); vi.setProductVersion(a, b, c, 0, 1033);
vi.setStringValues({ lang: 1033, codepage: 1200 }, {
  ProductName: 'AI PROTOCOL — Трилогия', FileDescription: 'AI PROTOCOL — Трилогия · Definitive Edition', CompanyName: 'AI PROTOCOL',
  OriginalFilename: 'AIProtocolTrilogy.exe', InternalName: 'AIProtocolTrilogy', ProductVersion: ver, FileVersion: ver,
});
vi.outputToResourceEntries(res.entries);
res.outputResource(pe);
fs.writeFileSync(exe, Buffer.from(pe.generate()));
console.log('exe ok', exe);
