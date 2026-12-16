// The admin app uses a small runtime bridge to the React global instead of
// importing React's type package. Keep JSX syntax typeable in the editor.
declare namespace JSX {
  type Element = any

  interface ElementChildrenAttribute {
    children: {}
  }

  interface IntrinsicElements {
    [elementName: string]: any
  }
}
