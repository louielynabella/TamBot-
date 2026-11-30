import { fieldErrors } from '../../services/api.js'

/** Message for a failed "link code" call, shared by the records table and the edit page. */
export function linkErrorMessage(err, strings) {
  const code = fieldErrors(err).code
  if (code === 'invalid_code') return strings.invalidCheck
  if (code === 'duplicate_code') return err.detail?.linkedTo ? strings.duplicateWith(err.detail.linkedTo) : strings.duplicate
  return strings.failed
}
