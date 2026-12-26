# Trip query of the Kia server (Europe)

What the integration gets through `hyundai_kia_connect_api`. All values are examples.

`POST /api/v1/spa/vehicles/<vehicle id>/tripinfo`

The library sends the request with the login of `kia_uvo`
(`VehicleManager.update_month_trip_info` and `update_day_trip_info`).

## Month

Request: `{"tripPeriodType": 0, "setTripMonth": "202606"}`

```json
{
  "tripPeriodType": 0,
  "monthTripDayCnt": 2,
  "tripDayList": [
    {"tripDayInMonth": "20260602", "tripCntDay": 1},
    {"tripDayInMonth": "20260610", "tripCntDay": 2}
  ],
  "tripDrvTime": 120, "tripIdleTime": 9, "tripDist": 100,
  "tripAvgSpeed": 50.0, "tripMaxSpeed": 120
}
```

## Day

Request: `{"tripPeriodType": 1, "setTripDay": "20260610"}`

```json
{
  "tripPeriodType": 1,
  "dayTripList": [{
    "tripDay": "20260610", "dayTripCnt": 2,
    "tripDrvTime": 15, "tripIdleTime": 2, "tripDist": 10,
    "tripAvgSpeed": 40, "tripMaxSpeed": 90,
    "tripList": [
      {"tripTime": "093000", "tripDrvTime": 9, "tripIdleTime": 1,
       "tripDist": 6, "tripAvgSpeed": 42, "tripMaxSpeed": 90},
      {"tripTime": "070000", "tripDrvTime": 6, "tripIdleTime": 1,
       "tripDist": 4, "tripAvgSpeed": 38, "tripMaxSpeed": 70}
    ]
  }]
}
```

## Fields

| Field | Meaning |
| --- | --- |
| `tripTime` | start, local time, HHMMSS |
| `tripDrvTime` | driving time in minutes |
| `tripIdleTime` | engine on while standing, in minutes |
| `tripDist` | distance in whole kilometres |
| `tripAvgSpeed`, `tripMaxSpeed` | km/h |

If there are no trips in the period, the library may raise `NoDataFound`; the integration
treats this as "no trips".
