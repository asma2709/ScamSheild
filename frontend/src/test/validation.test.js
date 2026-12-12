import { validateLogin, validateRegister } from "../utils/validation.js";

const ok = { name: "Priya Raman", email: "priya@college.edu", password: "Sturdy123", confirmPassword: "Sturdy123" };

describe("registration validation", () => {
  it("accepts valid input", () => expect(validateRegister(ok)).toEqual({}));
  it("requires a name", () => expect(validateRegister({ ...ok, name: " " }).name).toBeTruthy());
  it("rejects a bad email", () => expect(validateRegister({ ...ok, email: "nope" }).email).toBeTruthy());
  it("rejects short passwords", () => expect(validateRegister({ ...ok, password: "Ab1", confirmPassword: "Ab1" }).password).toBeTruthy());
  it("needs a letter and a number", () => {
    expect(validateRegister({ ...ok, password: "abcdefgh", confirmPassword: "abcdefgh" }).password).toBeTruthy();
    expect(validateRegister({ ...ok, password: "12345678", confirmPassword: "12345678" }).password).toBeTruthy();
  });
  it("detects mismatched passwords", () => expect(validateRegister({ ...ok, confirmPassword: "Other1234" }).confirmPassword).toBeTruthy());
});

describe("login validation", () => {
  it("accepts valid input", () => expect(validateLogin({ email: "a@b.co", password: "x" })).toEqual({}));
  it("flags empty fields", () => expect(Object.keys(validateLogin({ email: "", password: "" })).sort()).toEqual(["email", "password"]));
  it("flags a malformed email", () => expect(validateLogin({ email: "bad", password: "x" }).email).toBeTruthy());
});
