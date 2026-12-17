import { expect, test } from '@playwright/test'

const roleScreens: Record<string, string[]> = {
  Patient: ['SCR-03','SCR-04','SCR-05','SCR-06','SCR-07','SCR-08','SCR-09','SCR-10','SCR-11','SCR-12','SCR-13','SCR-14','SCR-15','SCR-16','SCR-17','SCR-18','SCR-19','SCR-20','SCR-28'],
  Doctor: ['SCR-11','SCR-15','SCR-21','SCR-22','SCR-23','SCR-24'],
  'Clinic staff': ['SCR-11','SCR-12','SCR-22','SCR-23','SCR-24'],
  Administrator: ['SCR-11','SCR-12','SCR-23','SCR-24','SCR-25','SCR-26','SCR-27','SCR-29','SCR-30','SCR-30A','SCR-31','SCR-32'],
}

test('all 33 proposal screens render through each permitted workspace index', async ({ page }) => {
  test.setTimeout(120_000)
  const homeScreens: Record<string, string> = { Patient: 'SCR-03', Doctor: 'SCR-21', 'Clinic staff': 'SCR-22', Administrator: 'SCR-29' }
  const demoAccounts: Record<string, string> = { Patient: 'Patient · Mohamed Nasreldeen', Doctor: 'Doctor · Ahmed Mohamed Nagay', 'Clinic staff': 'Clinic staff · Mohamed Ragab Ali', Administrator: 'Administrator · Alla Mohamed Ali' }
  await page.goto('/')
  for (const [role, screenIds] of Object.entries(roleScreens)) {
    await page.getByRole('button', { name: demoAccounts[role], exact: true }).click()
    await expect(page.locator('.screen-tag')).toContainText(homeScreens[role])
    await page.goto('/prototype')
    await expect(page.locator('.screen-card')).toHaveCount(33)
    for (const name of ['Alla Mohamed Ali','Mohamed Ragab Ali','Ahmed Mohamed Nagay','Mohamed Yasser','Mohamed Nasreldeen','Adham Ahmed']) await expect(page.locator('.project-team')).toContainText(name)
    for (const screenId of screenIds) {
      await page.locator(`a.screen-card[href="/screen/${screenId}"]`).click()
      await expect(page.locator('.screen-tag')).toContainText(screenId)
      await expect(page.locator('.page-content')).toBeVisible()
      await page.getByRole('button', { name: /Screen index/ }).click()
      await expect(page.getByRole('heading', { name: 'Smart Clinic Booking System' })).toBeVisible()
    }
    await page.goto('/screen/SCR-01')
    await expect(page.locator('.screen-tag')).toContainText('SCR-01')
    await page.getByRole('button', { name: /Sign out/ }).click()
    await expect(page).toHaveURL(/\/$/)
    await expect.poll(() => page.evaluate(() => localStorage.getItem('clinicUser'))).toBeNull()
  }

  await page.goto('/')
  await page.getByRole('button', { name: 'Create an account' }).click()
  await expect(page.getByRole('heading', { name: 'Create your account' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Create patient account' })).toBeVisible()
})

test('patient can join for a booked time, cancel, and accept its recovered offer', async ({ page }) => {
  test.setTimeout(45_000)
  await page.goto('/')
  await page.getByRole('button', { name: 'Patient · Mohamed Nasreldeen', exact: true }).click()
  await page.getByRole('button', { name: 'Find a doctor', exact: true }).click()
  await page.getByRole('button', { name: /Availability/ }).first().click()
  const doctorUrl = new URL(page.url())
  const doctorId = doctorUrl.searchParams.get('doctor')
  await expect(page.locator('.slot-button').first()).toBeVisible({ timeout: 15_000 })
  await page.locator('.slot-button').first().click()
  const startsAt = await page.evaluate(() => sessionStorage.getItem('selectedClinicSlot'))
  expect(startsAt).toBeTruthy()
  const localDate = startsAt!.slice(0, 10)
  const localTime = startsAt!.slice(11, 16)
  const [hour, minute] = localTime.split(':').map(Number)
  const endMinutes = hour * 60 + minute + 30
  const endTime = `${String(Math.floor(endMinutes / 60)).padStart(2, '0')}:${String(endMinutes % 60).padStart(2, '0')}`

  await page.getByRole('button', { name: /Review booking/ }).click()
  const bookingRequest = page.waitForResponse(response => response.url().endsWith('/api/appointments') && response.request().method() === 'POST')
  await page.getByRole('button', { name: /Confirm appointment/ }).click()
  const booking = await bookingRequest
  const appointmentId = (await booking.json()).id as string
  await expect(page.getByRole('heading', { name: "You're all set" })).toBeVisible()

  await page.goto(`/screen/SCR-17?doctor=${doctorId}`)
  await page.locator('input[name="date_from"]').fill(localDate)
  await page.locator('input[name="date_to"]').fill(localDate)
  await page.locator('input[name="time_from"]').fill(localTime)
  await page.locator('input[name="time_to"]').fill(endTime)
  await page.getByRole('button', { name: /Join waitlist/ }).click()
  await expect(page.getByRole('heading', { name: 'Your waitlist requests' })).toBeVisible()

  await page.goto(`/screen/SCR-11?appointment=${appointmentId}`)
  await page.getByRole('button', { name: 'Cancel appointment' }).click()
  await page.getByRole('button', { name: 'Confirm cancellation' }).click()
  await page.getByRole('button', { name: 'Waitlist', exact: true }).click()
  await page.getByRole('button', { name: /View offer/ }).click()
  await expect(page.getByRole('heading', { name: 'Recovered-slot offer' })).toBeVisible()
  await page.getByRole('button', { name: /Accept this time/ }).click()
  await expect(page.getByRole('heading', { name: 'My appointments' })).toBeVisible()
  await expect(page.getByText('HC-', { exact: false }).first()).toBeVisible()
})

test('all four roles land in their expected workspace', async ({ page }) => {
  const expected: Record<string, RegExp> = {
    Patient: /Good day, Mohamed/,
    Doctor: /Doctor dashboard/,
    'Clinic staff': /Daily appointment list/,
    Administrator: /A clear view of clinic operations/,
  }
  for (const [role, heading] of Object.entries(expected)) {
    await page.goto('/')
    const demoAccounts: Record<string, string> = { Patient: 'Patient · Mohamed Nasreldeen', Doctor: 'Doctor · Ahmed Mohamed Nagay', 'Clinic staff': 'Clinic staff · Mohamed Ragab Ali', Administrator: 'Administrator · Alla Mohamed Ali' }
    await page.getByRole('button', { name: demoAccounts[role], exact: true }).click()
    await expect(page.getByRole('heading', { name: heading }).first()).toBeVisible()
    await page.getByRole('button', { name: /Sign out/ }).click()
    await expect(page).toHaveURL(/\/$/)
    await expect.poll(() => page.evaluate(() => localStorage.getItem('clinicUser'))).toBeNull()
  }
})

test('administrator creates and edits catalog entries through the management screen', async ({ page }) => {
  test.setTimeout(60_000)
  const suffix = String(Date.now())
  const specialtyName = `UI Specialty ${suffix}`
  const renamed = `UI Care ${suffix}`
  const doctorName = `Dr. UI ${suffix}`
  await page.goto('/')
  await page.getByRole('button', { name: 'Administrator · Alla Mohamed Ali', exact: true }).click()
  await expect(page.locator('.screen-tag')).toContainText('SCR-29')
  await page.goto('/screen/SCR-26')

  await page.getByLabel('New specialty').fill(specialtyName)
  await page.getByRole('button', { name: 'Add specialty' }).click()
  const specialtyInput = page.getByRole('textbox', { name: `Specialty name ${specialtyName}` })
  await expect(specialtyInput).toHaveValue(specialtyName)
  await specialtyInput.fill(renamed)
  const specialtyRow = page.locator('tr').filter({ has: page.getByRole('textbox', { name: `Specialty name ${specialtyName}` }) })
  await specialtyRow.getByRole('button', { name: 'Save name' }).click()
  await expect(page.getByRole('textbox', { name: `Specialty name ${renamed}` })).toHaveValue(renamed)

  await page.getByLabel('Full name').fill(doctorName)
  await page.getByLabel('Email').fill(`ui-${suffix}@example.com`)
  await page.getByLabel('Phone').fill('+201000000088')
  await page.getByLabel('Specialty').first().selectOption({ label: renamed })
  await page.getByLabel('Room', { exact: true }).fill('UI-1')
  await page.getByLabel('Profile summary').fill('Synthetic UI test provider')
  const createDoctor = page.waitForResponse(response => response.url().endsWith('/api/admin/doctors') && response.request().method() === 'POST')
  await page.getByRole('button', { name: 'Add doctor' }).click()
  expect((await createDoctor).status()).toBe(201)
  const catalogResponse = page.waitForResponse(response => response.url().includes('/api/doctors') && response.request().method() === 'GET')
  await page.reload()
  expect((await catalogResponse).status()).toBe(200)
  await expect(page.locator('.screen-tag')).toContainText('SCR-26')
  const catalog = await (await catalogResponse).json() as Array<{name:string}>
  expect(catalog.some(item => item.name === doctorName)).toBe(true)
})
