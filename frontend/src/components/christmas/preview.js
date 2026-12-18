import { ref } from 'vue'

// This preview never writes to the account or its billing history.
export const bonus = import.meta.env.MODE === 'christmas-preview' ? ref(0) : null
